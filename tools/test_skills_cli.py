"""Exercise Vercel's skills CLI in isolated projects. Put 'skills' on PATH first."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
NAMES = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
TARGETS = ["--agent", "opencode", "pi"]


class SkillsCLI(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory(prefix="skills cli ")
        self.addCleanup(sandbox.cleanup)
        self.home = Path(sandbox.name) / "home"
        # 'skills list' detects installed agents from their configuration directories.
        (self.home / ".config/opencode").mkdir(parents=True)
        (self.home / ".pi/agent").mkdir(parents=True)
        self.env = dict(os.environ, HOME=str(self.home), DISABLE_TELEMETRY="1",
                        XDG_CONFIG_HOME=str(self.home / ".config"),
                        XDG_STATE_HOME=str(self.home / ".local/state"),
                        XDG_CACHE_HOME=str(self.home / ".cache"),
                        XDG_DATA_HOME=str(self.home / ".local/share"),
                        CI="1", PYTHONDONTWRITEBYTECODE="1")
        self.project = Path(sandbox.name) / "project"
        self.project.mkdir()

    def invoke(self, *args):
        result = subprocess.run(args, cwd=self.project, env=self.env, capture_output=True,
                                text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def install(self, name, *flags):
        self.invoke("skills", "add", str(ROOT), "--skill", name, *TARGETS, "-y", *flags)
        installed = self.project / ".agents/skills"
        expected = NAMES if name == "*" else [name]
        self.assertCountEqual([p.parent.name for p in installed.glob("*/SKILL.md")], expected)
        return installed

    def test_discovery_and_collection(self):
        listing = self.invoke("skills", "add", str(ROOT), "--list")
        for name in NAMES:
            self.assertIn(name, listing)
        self.install("*")
        result = json.loads(self.invoke("skills", "list", "--json", *TARGETS))
        self.assertCountEqual([entry["name"] for entry in result], NAMES)
        for entry in result:
            self.assertCountEqual(entry["agentIds"], ["opencode", "pi"])
            self.assertEqual(entry["status"], "tracked")

    def test_one_skill_at_a_time(self):
        for name in NAMES:
            with self.subTest(skill=name):
                self.project = self.home.parent / name
                self.project.mkdir()
                skill = self.install(name, "--copy") / name
                instructions = (skill / "SKILL.md").read_text(encoding="utf-8")
                for link in re.findall(r"\]\(([^)]+)\)", instructions):
                    self.assertTrue((skill / link).is_file(), link)
                mono = [sys.executable, "-B", skill / "scripts/mono.py"]
                target = self.project / "example.monojson"
                if name == "monodraw-edit":
                    self.invoke(*mono, "convert", ROOT / "examples/pipeline.monojson",
                                "-o", "sample.monopic")
                    self.invoke(*mono, "convert", "sample.monopic", "-o", target)
                    self.assertEqual(target.read_bytes(), (ROOT / "examples/pipeline.monojson").read_bytes())
                else:
                    if name == "monodraw-document":
                        plan = self.project / "queue.json"
                        plan.write_text(instructions.split("```json\n")[1].split("```")[0], encoding="utf-8")
                    else:
                        asset = "pipeline" if name == "monodraw-diagram" else "terminal"
                        plan = skill / "assets" / (asset + ".json")
                    self.invoke(*mono, "build", plan, "--strict", "-o", target)
                self.assertEqual(json.loads(self.invoke(*mono, "check", target))["canvases"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
