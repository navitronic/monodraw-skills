"""Run all public commands in fresh directories, including paths with spaces."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills/monodraw-document/scripts/mono.py"
PLAN = ROOT / "skills/monodraw-diagram/assets/pipeline.json"
EXAMPLE = ROOT / "examples/pipeline.monojson"


class Commands(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="monodraw tests ")
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.cli = self.work / "mock renderer"

    def invoke(self, *args, command=TOOL, status=0):
        result = subprocess.run([sys.executable, str(command), *map(str, args)],
                                env={**os.environ, "MONODRAW_CLI": str(self.cli)},
                                cwd=self.work, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_build_preview_convert(self):
        self.assertIn("Publish", self.invoke("preview", PLAN, "--strict").stdout)
        binary = self.work / "test document.monopic"
        self.invoke("build", PLAN, "-o", binary, "--strict")
        info = json.loads(self.invoke("check", binary).stdout)
        self.assertEqual(info["canvases"], 1)
        self.invoke("convert", binary, "-o", "return.monojson")
        self.assertEqual((self.work / "return.monojson").read_bytes(), EXAMPLE.read_bytes())
        self.invoke("build", PLAN, "-o", binary, status=2)
        self.invoke("convert", binary, "-o", binary, "--force", status=2)

    def test_patch_and_failure_cleanup(self):
        shapes = json.loads(self.invoke("inspect", EXAMPLE).stdout)["shapes"]
        ident = next(o["id"] for o in shapes if o.get("text") == "Failure log")
        changes = self.work / "changes.json"
        changes.write_text(json.dumps([{"id": ident, "text": "Job report"}]))
        self.invoke("patch", EXAMPLE, changes, "-o", "edit.monojson")
        result = self.invoke("inspect", "edit.monojson").stdout
        self.assertIn("Job report", result)
        self.assertNotIn("Failure log", result)
        changes.write_text(json.dumps([{"id": ident, "text": "New"}, {"id": "bad", "size": [0, 1]}]))
        self.invoke("patch", EXAMPLE, changes, "-o", "bad.monojson", status=2)
        self.assertFalse((self.work / "bad.monojson").exists())

    def test_missing_cli_and_native_args(self):
        self.assertIsNone(json.loads(self.invoke("doctor").stdout)["cli"])
        self.assertIn("unavailable", self.invoke("render", EXAMPLE, status=2).stderr)
        self.cli.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
        self.cli.chmod(0o755)
        self.assertEqual(self.invoke("render", EXAMPLE).stdout.splitlines(),
                         ["--unicode", "--trim-whitespace", str(EXAMPLE.resolve())])
        self.invoke("render", EXAMPLE, "--mode", "json", status=2)
        self.cli.write_text("#!/bin/sh\nexit 0\n")
        self.invoke("render", EXAMPLE, status=2)
        self.cli.write_text("#!/bin/sh\nexit 1\n")
        self.invoke("render", EXAMPLE, status=2)

    def test_warning_blocks_strict_build(self):
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        plan["nodes"][0]["at"] = [5, 8]
        (self.work / "plan.json").write_text(json.dumps(plan))
        error = self.invoke("build", "plan.json", "--strict", "-o", "overlap.monojson", status=2)
        self.assertIn("overlap", error.stderr)
        self.assertFalse((self.work / "overlap.monojson").exists())

    def test_output_symlink_is_protected(self):
        link = self.work / "link.monojson"
        source = self.work / "keep.txt"
        source.write_text("unchanged")
        link.symlink_to(source)
        self.invoke("build", PLAN, "-o", link, "--force", status=2)
        self.assertEqual(source.read_text(), "unchanged")

    def test_install_and_remove(self):
        command = ROOT / "install.py"
        for _ in range(2):
            self.invoke("--project", self.work, command=command)
        target = self.work / ".agents/skills"
        self.assertEqual(len(list(target.glob("*/SKILL.md"))), 4)
        for directory in target.iterdir():
            self.invoke("check", EXAMPLE, command=directory / "scripts/mono.py")
        self.invoke("--project", self.work, "--remove", command=command)
        self.assertEqual(list(target.iterdir()), [])

    def test_install_conflict_is_non_destructive(self):
        path = self.work / "monodraw-wireframe"
        path.mkdir()
        self.invoke("--directory", self.work, command=ROOT / "install.py", status=1)
        self.assertEqual(list(self.work.iterdir()), [path])

    def test_skills_and_references(self):
        files = list((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(files), 4)
        for skill in files:
            text = skill.read_text(encoding="utf-8")
            meta = text.split("---\n")[1]
            self.assertRegex(meta, r"^name: " + re.escape(skill.parent.name) + r"\n")
            self.assertRegex(meta, r"\ndescription: [^\n]{20,1024}\n$")
            self.assertRegex(skill.parent.name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            self.assertNotIn("../", text)
            self.assertIn("scripts/mono.py", text)
            self.assertTrue((skill.parent / "scripts/mono.py").is_file())
            for link in re.findall(r"\]\(([^)]+)\)", text):
                path = (skill.parent / link).resolve()
                self.assertTrue(path.is_relative_to(skill.parent) and path.is_file(), link)
        self.assertEqual(json.loads((ROOT / "package.json").read_text())["pi"]["skills"], ["./skills"])

    def test_catalog_lists_every_skill_once(self):
        catalog = json.loads((ROOT / "skills.sh.json").read_text(encoding="utf-8"))
        entries = [slug for section in catalog["groupings"] for slug in section["skills"]]
        folders = [skill.parent.name for skill in (ROOT / "skills").glob("*/SKILL.md")]
        self.assertCountEqual(entries, folders)
        self.assertFalse(catalog.get("hidden"))

    def test_standalone_resources_match_source(self):
        self.invoke(command=ROOT / "tools/sync_skills.py")

    def test_checked_in_outputs(self):
        self.invoke(command=ROOT / "tools/examples.py")


if __name__ == "__main__":
    unittest.main()
