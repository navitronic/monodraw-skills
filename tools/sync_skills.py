#!/usr/bin/env python3
"""Keep standalone skills in sync with the shared Monodraw implementation."""
import argparse
from pathlib import Path
import shutil
import sys

SKILLS = Path(__file__).resolve().parents[1] / "skills"
SOURCE = SKILLS / "monodraw-document"
REFERENCES = {
    "monodraw-diagram": ("capabilities.md", "plan.md"),
    "monodraw-wireframe": ("capabilities.md", "plan.md"),
    "monodraw-edit": ("capabilities.md", "format.md"),
}


def shared_files():
    for name, guides in REFERENCES.items():
        scripts = sorted((SOURCE / "scripts").glob("*.py"))
        references = [SOURCE / "references" / guide for guide in guides]
        for src in scripts + references:
            yield src, SKILLS / name / src.relative_to(SOURCE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="refresh the checked-in copies")
    args = parser.parse_args()
    stale = []
    for src, dst in shared_files():
        if dst.is_symlink() or dst.parent.is_symlink():
            sys.exit(f"Expected standalone files at {dst}")
        if dst.is_file() and src.read_bytes() == dst.read_bytes():
            continue
        if args.write:
            dst.parent.mkdir(exist_ok=True)
            shutil.copy(src, dst)
        else:
            stale.append(str(dst.relative_to(SKILLS)))
    if stale:
        sys.exit("Run python3 tools/sync_skills.py --write to refresh\n" + "\n".join(stale))
    print("All standalone skill resources are in sync.")


if __name__ == "__main__":
    main()
