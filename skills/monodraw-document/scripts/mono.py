#!/usr/bin/env python3
"""Generate and inspect Monodraw 1.7.x documents. Python 3.9+."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import zlib

from build import build
from native import check, describe, encode, load, patch, require, save, unused_points
from plan import prepare
from preview import preview

APPS = [Path("/Applications/Monodraw.app"), Path.home() / "Applications/Monodraw.app"]


def cli_path():
    override = os.environ.get("MONODRAW_CLI")
    if override:
        p = Path(override).expanduser()
        return p.resolve() if p.is_file() and os.access(p, os.X_OK) else None
    for app in APPS:
        p = app / "Contents/Resources/monodraw"
        if p.is_file() and os.access(p, os.X_OK):
            return p
    binary = shutil.which("monodraw")
    return Path(binary).resolve() if binary else None


def doctor():
    apps = []
    for app in APPS:
        plist = app / "Contents/Info.plist"
        if plist.is_file():
            with plist.open("rb") as stream:
                info = plistlib.load(stream)
            apps.append({"path": str(app), "version": info.get("CFBundleShortVersionString"),
                         "build": info.get("CFBundleVersion")})
    cli = cli_path()
    return {"platform": sys.platform, "applications": apps, "cli": str(cli) if cli else None,
            "target_model": 5, "target_releases": ["1.7", "1.7.1 (118)"]}


def render(path, mode="unicode"):
    cli = cli_path()
    require(cli, "Monodraw CLI unavailable. Use the Direct edition, set MONODRAW_CLI, or verify in the Mac app.")
    opts = {"unicode": ["--unicode", "--trim-whitespace"],
            "default": ["--trim-whitespace"], "json": ["--json"]}[mode]
    run = subprocess.run([str(cli), *opts, str(Path(path).resolve())],
                         capture_output=True, timeout=30, check=False)
    err = run.stderr.decode("utf-8", "replace").strip()
    require(run.returncode == 0 and run.stdout.strip(),
            f"native renderer returned {run.returncode} or no content. {err[:500]}")
    if err:
        print(f"Monodraw stderr: {err[:1000]}", file=sys.stderr)
    out = run.stdout.decode("utf-8")
    if mode == "json":
        json.loads(out)
    return out


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="report installed app versions and CLI location")
    for cmd, doc in [
        ("build", "plan JSON to an editable .monojson or .monopic"),
        ("preview", "approximate review of a plan on stdout"),
        ("check", "validate a v5 document graph"),
        ("inspect", "print a document inventory as JSON"),
        ("convert", "convert between v5 containers without rebuilding shapes"),
        ("patch", "apply targeted changes by shape UUID to a new file"),
        ("render", "export via the installed Monodraw CLI to stdout"),
    ]:
        p = sub.add_parser(cmd, help=doc)
        p.add_argument("source", type=Path)
        if cmd == "patch":
            p.add_argument("changes", type=Path, help="JSON array of patch operations")
        if cmd in ("build", "convert", "patch"):
            p.add_argument("-o", "--output", required=True, type=Path)
            p.add_argument("--force", action="store_true", help="replace an existing output")
        if cmd in ("build", "preview"):
            p.add_argument("--strict", action="store_true", help="fail on layout warnings")
        if cmd == "render":
            p.add_argument("--mode", choices=["unicode", "default", "json"], default="unicode")
    return parser.parse_args()


def report(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main():
    args = arguments()
    cmd = args.cmd
    if cmd == "doctor":
        return report(doctor())
    doc = load(args.source)
    if cmd in ("build", "preview"):
        plan, warnings = prepare(doc)
        if cmd == "preview" or args.strict:
            drawing, notes = preview(plan)
            warnings.extend(notes)
        for note in warnings:
            print(f"warning: {note}", file=sys.stderr)
        if args.strict:
            require(not warnings, "resolve warnings before strict output")
        if cmd == "preview":
            return sys.stdout.write(drawing)
        doc = build(plan)
    root, index, owners = check(doc)
    if cmd == "check":
        return report({"model": 5, "canvases": len(root["canvas_refs"]), "objects": len(index),
                       "unused_static_points": unused_points(index, owners),
                       "validation": "structure only"})
    if cmd == "inspect":
        return report(describe(doc))
    if cmd == "render":
        return sys.stdout.write(render(args.source, args.mode))
    if cmd == "patch":
        doc = patch(doc, load(args.changes))
    for source in (args.source, getattr(args, "changes", None)):
        if source:
            require(args.output.resolve() != source.resolve(), "keep the source, use a new output path")
    save(args.output, encode(doc, args.output.suffix.lower()), args.force)
    print(f"Wrote {args.output} ({len(index)} objects, graph checked)")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, EOFError, zlib.error, RecursionError, subprocess.TimeoutExpired,
            plistlib.InvalidFileException) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(2)
