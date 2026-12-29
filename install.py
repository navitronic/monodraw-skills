#!/usr/bin/env python3
"""Link this checkout into the shared OpenCode and Pi skills directory."""
import argparse
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parent / "skills"


def install(dest, remove=False):
    entries = []
    for path in sorted(SOURCE.glob("monodraw-*/SKILL.md")):
        source = path.parent
        link = dest / source.name
        same = link.is_symlink() and link.resolve() == source
        if (link.is_symlink() or link.exists()) and not same:
            raise ValueError(f"keeping existing entry {link}. Resolve the conflict first.")
        if same == remove:
            entries.append((source, link))
    if not entries:
        print("No changes needed.")
        return
    if not remove:
        dest.mkdir(parents=True, exist_ok=True)
    for source, link in entries:
        if remove:
            link.unlink()
            print(f"Removed link {link}")
        else:
            link.symlink_to(source, target_is_directory=True)
            print(f"Linked {link}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--project", type=Path, help="link into PROJECT/.agents/skills")
    dest.add_argument("--user", action="store_true", help="link into ~/.agents/skills")
    dest.add_argument("--directory", type=Path, help="custom skills directory")
    parser.add_argument("--remove", action="store_true", help="remove only links to this checkout")
    args = parser.parse_args()
    if args.project and not args.project.expanduser().is_dir():
        parser.error("choose an existing project directory")
    target = args.directory or (args.project or Path.home()) / ".agents/skills"
    try:
        install(target.expanduser().resolve(), args.remove)
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"Installation failed. {exc}")


if __name__ == "__main__":
    main()
