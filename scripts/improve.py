#!/usr/bin/env python3
"""Keep a change only if it improves an axis and harms none.

    python scripts/improve.py next       what to work on, taken from the measurement itself
    python scripts/improve.py gate       compare the tree with the accepted baseline; exit 1 if any axis got worse
    python scripts/improve.py accept     raise the baseline after an improvement and append it to the history

The loop is recursive because it measures its own tooling: these axes, the tests of this script
and the docs are part of what is scored. Adding an axis counts as an improvement, and removing
one counts as a regression, so the bar can only rise.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
BASELINE = ROOT / "improve" / "baseline.json"
HISTORY = ROOT / "improve" / "history.jsonl"
SHARDS = min(4, os.cpu_count() or 1)

# Every axis must give the same number on every machine, so timings are shown but never scored.
AXES = {
    "tests_failed": "min",
    "tests_collected": "max",
    "commands": "max",
    "undocumented_commands": "min",
    "broken_doc_links": "min",
    "runtime_dependencies": "min",
    "native_api_platforms": "max",
    "first_run_encodes": "min",
    "repeat_run_encodes": "min",
}


def compare(baseline: dict[str, float], current: dict[str, float]) -> dict[str, Any]:
    """Per-axis movement and the verdict: ``regressed``, ``improved`` or ``equal``."""
    better, worse = [], []
    for axis in sorted(baseline.keys() | current.keys()):
        if axis not in current:
            worse.append(axis)
        elif axis not in baseline:
            better.append(axis)
        elif current[axis] != baseline[axis]:
            up = current[axis] > baseline[axis]
            (better if up == (AXES.get(axis) == "max") else worse).append(axis)
    return {"verdict": "regressed" if worse else "improved" if better else "equal",
            "better": better, "worse": worse}


def _environment(scratch: Path) -> dict[str, str]:
    return {**os.environ, "PYTHONPATH": str(SRC), "TRNDSTTR_MEDIA_STATE": str(scratch / "state")}


def run_tests(scratch: Path) -> tuple[dict[str, float], dict[str, Any]]:
    """The whole suite, split by file into parallel shards."""
    files = sorted((ROOT / "tests").glob("test_*.py"), key=lambda path: -path.stat().st_size)

    def shard(index: int) -> Path:
        report = scratch / f"shard-{index}.xml"
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}",
                        f"--basetemp={scratch / f'pytest-{index}'}", *map(str, files[index::SHARDS])],
                       cwd=ROOT, env=_environment(scratch), stdout=subprocess.DEVNULL, check=False)
        return report

    with ThreadPoolExecutor(SHARDS) as pool:
        cases = [case for report in pool.map(shard, range(SHARDS)) for case in ET.parse(report).iter("testcase")]
    # A subtest failure is reported as an extra entry with the same name, so names are counted once.
    names = {(case.get("classname"), case.get("name")) for case in cases}
    failed = {}
    for case in cases:
        problem = next((node for node in case if node.tag in ("failure", "error")), None)
        if problem is not None:
            failed[f"{case.get('classname')}::{case.get('name')}"] = (problem.get("message") or "")[:400]
    slow = sorted(cases, key=lambda case: -float(case.get("time") or 0))[:5]
    return ({"tests_failed": len(failed), "tests_collected": len(names)},
            {"failed_tests": dict(sorted(failed.items())),
             "slowest_tests": [f"{float(case.get('time') or 0):.1f}s {case.get('name')}" for case in slow]})


def check_surface() -> tuple[dict[str, float], dict[str, Any]]:
    """Commands, docs and dependencies, read from the parser and files rather than from prose."""
    from trndsttr_media import cli, upload
    commands = sorted(next(action for action in cli.build_parser()._actions
                           if isinstance(action, argparse._SubParsersAction)).choices)
    documents = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
    text = "\n".join(path.read_text(encoding="utf-8") for path in documents)
    undocumented = [name for name in commands if not re.search(rf"\bmedia {name}\b", text)]
    broken = [f"{path.relative_to(ROOT)} -> {target}" for path in documents
              for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", path.read_text(encoding="utf-8"))
              if "://" not in target and not target.startswith("mailto:") and not (path.parent / target).exists()]
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return ({"commands": len(commands), "undocumented_commands": len(undocumented),
             "broken_doc_links": len(broken), "runtime_dependencies": len(project["dependencies"]),
             "native_api_platforms": len(upload.DEFAULT_TOKEN_ENV)},
            {"undocumented": undocumented, "broken_links": broken,
             "no_native_api": sorted(upload.API_UNAVAILABLE)})


def count_encodes(scratch: Path) -> tuple[dict[str, float], dict[str, Any]]:
    """FFmpeg encodes behind one source on five platforms, for the first run and an unchanged repeat."""
    from trndsttr_media import media, publish
    source = scratch / "source.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=1",
                    "-pix_fmt", "yuv420p", str(source)], check=True)
    job = scratch / "job.json"
    job.write_text(json.dumps({
        "kind": publish.KIND, "schema_version": publish.SCHEMA_VERSION, "source": source.name, "title": "probe",
        "platforms": {name: {"surface": "none"} for name in ("youtube", "vimeo", "linkedin", "tiktok", "x")}}))
    encodes: list[Any] = []
    original = media.run_argv

    def counting(argv: Any, **kwargs: Any) -> Any:
        if "libx264" in argv:
            encodes.append(argv)
        return original(argv, **kwargs)

    media.render.__kwdefaults__["runner"] = counting
    try:
        totals = []
        for _ in range(2):
            code, _report = publish.run_job(job)
            if code != 0:
                raise SystemExit("improve: the probe job failed; run `media publish` on a small file to see why")
            totals.append(len(encodes))
    finally:
        media.render.__kwdefaults__["runner"] = original
    return {"first_run_encodes": totals[0], "repeat_run_encodes": totals[1] - totals[0]}, {}


def measure() -> dict[str, Any]:
    sys.path.insert(0, str(SRC))
    axes: dict[str, float] = {}
    findings: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="improve-") as name:
        scratch = Path(name)
        for step in (check_surface, lambda: count_encodes(scratch), lambda: run_tests(scratch)):
            values, notes = step()
            axes |= values
            findings |= notes
    return {"axes": {axis: axes[axis] for axis in AXES}, "findings": findings}


def load_baseline(ref: str | None) -> dict[str, float]:
    """The accepted scores, from ``ref`` when it has any, so a branch cannot lower its own bar."""
    if ref:
        shown = subprocess.run(["git", "show", f"{ref}:{BASELINE.relative_to(ROOT)}"], cwd=ROOT,
                               capture_output=True, text=True, check=False)
        if shown.returncode == 0:
            return json.loads(shown.stdout)["axes"]
    return json.loads(BASELINE.read_text(encoding="utf-8"))["axes"] if BASELINE.is_file() else {}


def next_targets(measured: dict[str, Any]) -> list[str]:
    """Work items in the order they block the pipeline; each names the thing to change."""
    findings = measured["findings"]
    return ([f"fix failing test {name}" for name in findings["failed_tests"]]
            + [f"repair doc link {link}" for link in findings["broken_links"]]
            + [f"document `media {name}`" for name in findings["undocumented"]]
            + ["stop the repeat run from encoding again"] * bool(measured["axes"]["repeat_run_encodes"])
            + [f"speed up {name}" for name in findings["slowest_tests"][:2]]
            + [f"re-check whether {name} now offers an upload API this repo can adopt (docs/POSTURE.md)"
               for name in findings["no_native_api"]]
            + ["add an axis for the last defect that no axis caught"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("next", "gate", "accept"))
    parser.add_argument("--baseline-ref", metavar="REF", help="read the baseline from this git ref, e.g. origin/main")
    parser.add_argument("--note", default="", help="one line for the history (accept)")
    args = parser.parse_args(argv)
    measured = measure()
    result = {**compare(load_baseline(args.baseline_ref), measured["axes"]), **measured}
    if args.action == "next":
        result["next"] = next_targets(measured)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.action == "gate":
        return int(result["verdict"] == "regressed")
    if args.action == "accept":
        if result["verdict"] != "improved" or measured["axes"]["tests_failed"]:
            print("improve: not accepted; it needs a better axis, no worse one and no failing test", file=sys.stderr)
            return 1
        BASELINE.parent.mkdir(exist_ok=True)
        BASELINE.write_text(json.dumps({"schema_version": 1, "axes": measured["axes"]}, indent=2) + "\n")
        with HISTORY.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                     "better": result["better"], "axes": measured["axes"], "note": args.note},
                                    ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
