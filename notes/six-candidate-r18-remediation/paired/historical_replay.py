"""Inventory all published private probes and replay isolated diagnostic drivers.

Every archive entry is accounted for. A process completion, blocked historical
fixture or raw-text difference is not a semantic acceptance result; normative
source/transaction assertions remain in the independent contract suites.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # R18: this copy lives in notes/six-candidate-r18-remediation/paired/
ARCHIVE = ROOT / "notes/review-evidence"
HELPERS = {"harness", "base", "common", "worlds", "model", "tf6_contract", "common7",
           "h7", "lib", "lib13", "a7lib", "exp_crash_lib", "rc", "r14lib", "hx0", "h0", "h1", "h",
           # R15: Anthony's library modules; only environment-setup loops at top level.
           "alib", "x0h", "x1common"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def classify(path):
    text = path.read_text()
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return "syntax_context", str(exc)
    if path.stem in HELPERS or path.parent.name == "stub":
        return "helper", "Inspected helper/module name; imported by its owning driver, not a standalone episode."
    if any(word in path.stem.lower() for word in ("restore", "rerun_all", "run_all")):
        return "aggregate_or_restorer", "Historical restoration/aggregate runner is never invoked; outputs could overwrite archive records."
    body = [node for node in tree.body if not isinstance(node, (
        ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    has_print = any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "print" for statement in body for node in ast.walk(statement))
    has_flow = any(isinstance(node, (ast.For, ast.While, ast.Try, ast.With, ast.If)) for node in body)
    if not has_print and not has_flow:
        return "definition_or_fixture", "No standalone control-flow/printing driver; definitions/data remain archived and are not counted as episodes."
    return "driver", "Run with isolated imports, canonical immutable Git controls, write/network/process quarantine and bounded timeout."


def argument_sets(path):
    if path.name == "t_tf6_red2.py":
        return [["x0"], ["x1"]]
    if path.name == "t_trig.py" and "r14-5963aa9" in str(path):
        return [["x0:new"], ["x0:v16"], ["x1:new"], ["x1:v14"]]
    if path.name == "t0_price.py" and "r14-5963aa9" in str(path):
        return [["new", "v16"]]
    return [[]]


def outcome(returncode, raw):
    if "R18_REPLAY_BLOCKED_" in raw:
        return "blocked_archive_or_external_effect"
    if returncode == 0:
        return "process_completed"
    if "ModuleNotFoundError" in raw or "FileNotFoundError" in raw:
        return "missing_historical_fixture_dependency"
    if "AssertionError" in raw:
        return "diagnostic_assertion_requires_semantic_adjudication"
    if "usage:" in raw.lower() or "IndexError: list index out of range" in raw:
        return "historical_arguments_or_context_required"
    return "diagnostic_execution_error"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--inventory-only", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(HERE)
    output.mkdir(parents=True, exist_ok=False)
    entries = []
    jobs = []
    for path in sorted(ARCHIVE.rglob("*.py")):
        kind, reason = classify(path)
        row = {"path": str(path.relative_to(ROOT)), "sha256": sha(path),
               "kind": kind, "reason": reason, "argument_sets": argument_sets(path) if kind == "driver" else []}
        entries.append(row)
        if kind == "driver":
            jobs.extend((path, values) for values in row["argument_sets"])
    (output / "inventory.json").write_text(json.dumps({
        "scope": "All published Kevin/Wesley/review-evidence Python entries; helpers, restorers and semantic outcomes distinguished.",
        "classification_counts": dict(Counter(row["kind"] for row in entries)), "entries": entries}, indent=2) + "\n")
    if args.inventory_only:
        print(json.dumps({"entries": len(entries), "driver_invocations": len(jobs), "inventory_only": True}))
        return
    all_job_count = len(jobs)
    if args.limit is not None:
        jobs = jobs[:args.limit]

    def run(index_job):
        index, (path, values) = index_job
        stem = f"{index:04d}"
        temporary = Path(tempfile.mkdtemp(prefix="oro-r18-replay-job-"))
        command = [sys.executable, str(HERE / "historical_child.py"), str(path), *values]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", ORO_REPLAY_TEMP_PARENT=str(temporary))
        start = time.monotonic()
        timeout = False
        try:
            with (output / (stem + ".stdout")).open("xb") as stdout, (output / (stem + ".stderr")).open("xb") as stderr:
                try:
                    result = subprocess.run(command, cwd=ROOT, env=env, stdout=stdout, stderr=stderr, timeout=args.timeout)
                    code = result.returncode
                except subprocess.TimeoutExpired:
                    timeout = True
                    code = None
        finally:
            shutil.rmtree(temporary)
        raw = (output / (stem + ".stdout")).read_text(errors="replace") + (output / (stem + ".stderr")).read_text(errors="replace")
        record = {"index": index, "script": str(path.relative_to(ROOT)), "script_sha256": sha(path),
                  "arguments": values, "command": command, "returncode": code,
                  "elapsed_seconds": time.monotonic() - start,
                  "outcome": "bounded_timeout" if timeout else outcome(code, raw),
                  "stdout_sha256": sha(output / (stem + ".stdout")),
                  "stderr_sha256": sha(output / (stem + ".stderr")),
                  "semantic_verdict": "Not inferred from exit status. Independent source/native acceptance and explicit changed-case adjudication are required."}
        (output / (stem + ".json")).write_text(json.dumps(record, indent=2) + "\n")
        return record

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        rows = list(executor.map(run, enumerate(jobs)))
    report = {"scope": "Audited isolated historical diagnostic replay; no official score or blanket correctness claim.",
              "archive_entries": len(entries), "catalogued_driver_invocations": all_job_count,
              "attempted_invocations": len(rows), "complete_inventory_attempted": len(rows) == all_job_count,
              "classification_counts": dict(Counter(row["kind"] for row in entries)),
              "outcomes": dict(Counter(row["outcome"] for row in rows)), "records": rows}
    (output / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "records"}))


if __name__ == "__main__":
    main()
