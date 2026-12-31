#!/usr/bin/env python3
"""Run test prompts through OpenCode and collect Monodraw documents, PNGs and a report."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
MONO = ROOT / "skills/monodraw-document/scripts/mono.py"
DEFAULT_PROMPTS = ROOT / "tests/prompts.json"


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prompts",
        type=Path,
        default=DEFAULT_PROMPTS,
        help="JSON list of test cases (default: tests/prompts.json)",
    )
    parser.add_argument(
        "--only",
        action="append",
        metavar="ID",
        help="run only this case id; repeat for several",
    )
    parser.add_argument("--model", help="OpenCode model reference, e.g. provider/model")
    parser.add_argument(
        "--out",
        type=Path,
        help="output run directory (default: build/prompt-tests/<timestamp>)",
    )
    parser.add_argument(
        "--timeout", type=int, default=300, help="seconds per case (default 300)"
    )
    parser.add_argument(
        "--jobs", type=int, default=1, help="cases to run in parallel (default 1)"
    )
    parser.add_argument("--list", action="store_true", help="list case ids and exit")
    return parser.parse_args()


def load_cases(path, only):
    cases = json.loads(path.read_text(encoding="utf-8"))
    if only:
        known = {case["id"] for case in cases}
        missing = [cid for cid in only if cid not in known]
        if missing:
            raise SystemExit(f"unknown case id: {', '.join(missing)}")
        cases = [case for case in cases if case["id"] in only]
    return cases


def prepare_workspace(case, workspace):
    skills = workspace / ".agents/skills"
    skills.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(ROOT / "skills", skills)
    source = case.get("input")
    if source:
        src = (ROOT / source).resolve()
        if not src.is_file():
            raise FileNotFoundError(f"input file not found: {source}")
        shutil.copy2(src, workspace / src.name)


def opencode_command(case, model):
    prompt = (
        f"{case['prompt']}\n\n"
        f"Save the final Monodraw document as `{case['output']}` in the current directory."
    )
    command = [
        "opencode",
        "run",
        "--auto",
        "--format",
        "json",
        "--title",
        f"prompt-test {case['id']}",
    ]
    if model:
        command += ["--model", model]
    return command + [prompt]


def parse_transcript(raw):
    text, session, cost, tokens = [], None, 0.0, {"input": 0, "output": 0}
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        session = event.get("sessionID") or session
        part = event.get("part") or {}
        if event.get("type") == "text" and part.get("text"):
            text.append(part["text"])
        if event.get("type") == "step_finish":
            cost += part.get("cost") or 0
            for key in tokens:
                tokens[key] += (part.get("tokens") or {}).get(key) or 0
    return {"text": "\n".join(text), "session": session, "cost": cost, "tokens": tokens}


def make_png(document, target):
    if not shutil.which("qlmanage"):
        raise RuntimeError("qlmanage unavailable; PNG export needs macOS Quick Look")
    with tempfile.TemporaryDirectory(prefix="monodraw png ") as tmp:
        run = subprocess.run(
            ["qlmanage", "-t", "-s", "2000", "-o", tmp, str(document)],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        produced = Path(tmp) / (document.name + ".png")
        if run.returncode != 0 or not produced.is_file():
            raise RuntimeError(
                f"qlmanage failed ({run.returncode}): {run.stderr.strip()[:300]}"
            )
        shutil.move(str(produced), target)


def run_case(case, run_dir, model, timeout):
    cid = case["id"]
    workspace = run_dir / "work" / cid
    result = {
        "id": cid,
        "skill": case.get("skill"),
        "prompt": case["prompt"],
        "status": "failed",
        "error": None,
        "session": None,
        "cost": 0,
        "tokens": {},
        "duration_s": 0,
        "document": None,
        "png": None,
        "preview": None,
        "response": "",
    }
    start = time.monotonic()
    try:
        workspace.mkdir(parents=True, exist_ok=True)
        prepare_workspace(case, workspace)
        run = subprocess.run(
            opencode_command(case, model),
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        (run_dir / f"{cid}.opencode.log").write_text(
            run.stdout + ("\n--- stderr ---\n" + run.stderr if run.stderr else ""),
            encoding="utf-8",
        )
        meta = parse_transcript(run.stdout)
        result.update(session=meta["session"], cost=meta["cost"], tokens=meta["tokens"])
        result["response"] = meta["text"]
        if run.returncode != 0:
            raise RuntimeError(
                f"opencode exited {run.returncode}: {run.stderr.strip()[:300]}"
            )

        produced = workspace / case["output"]
        if not produced.is_file():
            candidates = sorted(
                (
                    p
                    for p in workspace.rglob("*.monojson")
                    if p.resolve() != (ROOT / case.get("input", "")).resolve()
                    and p.name != Path(case.get("input", "")).name
                ),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            if not candidates:
                raise RuntimeError(
                    f"expected {case['output']}, found no .monojson output"
                )
            produced = candidates[0]

        document = run_dir / f"{cid}.monojson"
        shutil.copy2(produced, document)
        result["document"] = document.name

        check = subprocess.run(
            [sys.executable, str(MONO), "check", str(document)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if check.returncode != 0:
            raise RuntimeError(f"document check failed: {check.stderr.strip()[:300]}")
        (run_dir / f"{cid}.check.json").write_text(check.stdout, encoding="utf-8")

        preview = subprocess.run(
            [sys.executable, str(MONO), "render", str(document), "--mode", "unicode"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if preview.returncode == 0 and preview.stdout.strip():
            (run_dir / f"{cid}.txt").write_text(preview.stdout, encoding="utf-8")
            result["preview"] = f"{cid}.txt"

        png = run_dir / f"{cid}.png"
        make_png(document, png)
        result["png"] = png.name
        result["status"] = "passed"
    except subprocess.TimeoutExpired:
        result["error"] = f"timed out after {timeout}s"
    except Exception as exc:
        result["error"] = str(exc)
    result["duration_s"] = round(time.monotonic() - start, 1)
    return result


def write_report(run_dir, results):
    lines = [
        "# Monodraw prompt test run",
        "",
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "| Case | Skill | Status | Document | PNG | Duration | Cost | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in results:
        doc = f"[{item['document']}]({item['document']})" if item["document"] else ""
        png = f"[{item['png']}]({item['png']})" if item["png"] else ""
        notes = (item["error"] or "").replace("|", "\\|")
        lines.append(
            f"| {item['id']} | {item['skill']} | {item['status']} | {doc} | {png} | "
            f"{item['duration_s']}s | ${item['cost']:.4f} | {notes} |"
        )
    passed = sum(1 for item in results if item["status"] == "passed")
    lines += ["", f"{passed} of {len(results)} cases passed.", ""]
    (run_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    args = arguments()
    cases = load_cases(args.prompts.resolve(), args.only)
    if args.list:
        for case in cases:
            print(f"{case['id']}\t{case.get('skill', '')}")
        return
    if not shutil.which("opencode"):
        raise SystemExit("opencode CLI not found on PATH")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir = (args.out or ROOT / "build/prompt-tests" / stamp).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    def execute(case):
        result = run_case(case, run_dir, args.model, args.timeout)
        mark = "PASS" if result["status"] == "passed" else f"FAIL ({result['error']})"
        print(f"{case['id']}: {mark}", flush=True)
        return result

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(execute, cases))
    (run_dir / "results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    write_report(run_dir, results)
    print(f"Results in {run_dir}")


if __name__ == "__main__":
    main()
