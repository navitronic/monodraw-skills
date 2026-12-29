#!/usr/bin/env python3
"""Rebuild example outputs or exercise them with Monodraw's renderer on macOS."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/monodraw-document/scripts"))

from build import build
from mono import cli_path, render
from native import encode, load, require, save
from plan import prepare
from preview import preview


def examples():
    for path in sorted((ROOT / "skills").glob("*/assets/*.json")):
        plan, warnings = prepare(load(path))
        text, issues = preview(plan)
        require(not warnings + issues, f"{path} {warnings + issues}")
        yield path.stem, build(plan), text


def smoke(name, doc, directory):
    outputs = []
    for ext in (".monojson", ".monopic"):
        path = directory / (name + ext)
        save(path, encode(doc, ext))
        raw = render(path)
        for obj in doc["object_list"]:
            if obj["type_id"] == 27:
                for row in obj.get("text", "").splitlines():
                    words = " ".join(row.split())
                    require(words in " ".join(raw.split()), f"{path.name} missing text {words!r}")
        outputs.append(raw)
    require(outputs[0] == outputs[1], f"{name} container render mismatch")
    print(f"\n{name} — native Unicode\n{outputs[0]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true", help="check text and compare both native containers")
    parser.add_argument("--write", action="store_true", help="refresh the tracked examples")
    args = parser.parse_args()
    if args.native and not cli_path():
        parser.error("native check needs Monodraw Direct on macOS. Set MONODRAW_CLI if needed.")
    with TemporaryDirectory() as work:
        for name, doc, text in examples():
            for ext, contents in ((".monojson", encode(doc, ".monojson")), (".txt", text.encode())):
                path = ROOT / "examples" / (name + ext)
                if args.write:
                    save(path, contents, force=True)
                elif path.read_bytes() != contents:
                    sys.exit(f"{path.name} is stale. Regenerate with --write.")
            if args.native:
                smoke(name, doc, Path(work))
            else:
                print(f"{name} ({len(doc['object_list'])} objects)")


if __name__ == "__main__":
    main()
