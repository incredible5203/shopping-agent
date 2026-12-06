"""Run the R15 paired native behavioral gate: control (62b7640) versus current.

Usage (from private/oro):
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python3 notes/six-candidate-r15-remediation/paired/run_paired.py OUTPUT_DIR \
      [--tests tests/a.py ... | --source-selection notes/six-candidate-r15-remediation/run_source_suite.py] \
      [--replays all|none|ID,ID] [--workers 6] [--shards-per-tree 3] [--work SCRATCH_DIR] [--keep-trees]
      [--current-commit COMMIT]   # null validation: both sides from immutable objects

OUTPUT_DIR (must not exist) receives only small exclusive records: the tree
manifest, per-job JSONL/JSON traces, raw logs, a job ledger, input-stability
proof and the comparison. Trees are materialized under --work (default: the
session scratchpad) and removed afterwards unless --keep-trees. Both trees run
the same test files and replay cases with identical environments, including a
fixed PYTHONHASHSEED so set iteration cannot create spurious differences.
Exit status reflects tool integrity only; behavioral differences are reported
in comparison.json and are never inferred from exit codes or console text.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REAL = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "replays"))
import materialize
import compare
from cases import CASES

DEFAULT_WORK = Path("/tmp/claude-1000/s/299790369037/scratchpad")
DEFAULT_TESTS = [
    "tests/test_six_candidate_r14_single_acceptance.py",
    "tests/test_six_candidate_r14_multi_acceptance.py",
    "tests/test_six_candidate_r14_mixed_acceptance.py",
    "tests/test_single_specialization_policy.py",
    "tests/test_multi_specialization_policy.py",
    "tests/test_mixed_specialization_policy.py",
    "tests/test_single_specialization_common.py",
    "tests/test_multi_specialization_common.py",
    "tests/test_mixed_specialization_common.py",
    "tests/test_specialist_candidate_parity.py",
]


def source_selection(runner: Path, tests_root: Path) -> list[str]:
    """Extract the literal path list and glob patterns from run_source_suite.py."""
    tree = ast.parse(runner.read_text())
    paths, patterns = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "paths" for t in node.targets) \
                and isinstance(node.value, ast.List):
            paths.update(ast.literal_eval(node.value))
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("test_") \
                and node.value.endswith("*.py"):
            patterns.add(node.value)
    for pattern in patterns:
        paths.update("tests/" + path.name for path in tests_root.glob(pattern))
    assert paths, "empty source selection"
    return sorted(paths)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shard(paths: list[str], root: Path, count: int) -> list[list[str]]:
    shards = [[] for _ in range(max(1, count))]
    weights = [0] * len(shards)
    for path in sorted(paths, key=lambda p: (-(root / p).stat().st_size, p)):
        index = weights.index(min(weights))
        shards[index].append(path)
        weights[index] += (root / path).stat().st_size
    return [rows for rows in shards if rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--tests", nargs="*")
    parser.add_argument("--source-selection")
    parser.add_argument("--replays", default="all")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--shards-per-tree", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=2400)
    parser.add_argument("--work", default=str(DEFAULT_WORK))
    parser.add_argument("--keep-trees", action="store_true")
    parser.add_argument("--control-commit", default=materialize.CONTROL_COMMIT)
    parser.add_argument("--current-commit", help="null/diagnostic mode: take current sources from this commit instead of the working tree")
    args = parser.parse_args()
    assert 1 <= args.workers <= 6, "at most six parallel workers"
    mode = os.environ.get("ORO_PARITY_ARTIFACTS", "0")
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    work = Path(args.work).resolve() / ("paired-" + output.name + "-" + str(int(time.time())))
    started = time.time()
    manifest = materialize.materialize(work, control_commit=args.control_commit, current_commit=args.current_commit)
    roots = {side: Path(manifest["trees"][side]["root"]) for side in ("control", "current")}
    if args.source_selection:
        tests = source_selection(REAL / args.source_selection, roots["current"] / "tests")
    else:
        tests = args.tests if args.tests is not None else DEFAULT_TESTS
    missing = [p for p in tests if not (roots["current"] / p).is_file()]
    assert not missing, ("selected tests absent from snapshot", missing)
    replay_ids = [] if args.replays == "none" else sorted(CASES) if args.replays == "all" else args.replays.split(",")
    assert all(case in CASES for case in replay_ids), replay_ids
    test_shards = shard(tests, roots["current"], args.shards_per_tree)
    manifest.update({"selection": {"tests": tests, "shards": test_shards, "replays": replay_ids},
                     "environment": {"ORO_PARITY_ARTIFACTS": mode, "PYTHONHASHSEED": "0",
                                     "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH_prefix": "/tmp/oro-private-test-deps"},
                     "tool_sha256": {path.name: sha(path) for path in sorted(HERE.glob("*.py"))}
                     | {"replays/" + path.name: sha(path) for path in sorted((HERE / "replays").glob("*.py"))}})
    with (output / "manifest.json").open("x") as handle:
        json.dump(manifest, handle, indent=1, sort_keys=True)
        handle.write("\n")
    for side in roots:
        (output / side).mkdir()

    def environment(side):
        root = roots[side]
        env = {key: value for key, value in os.environ.items()
               if key not in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN")}
        env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "ORO_PARITY_ARTIFACTS": mode,
                    "PYTHONPATH": os.pathsep.join(["/tmp/oro-private-test-deps", str(root / "paired_replays")]),
                    "PAIRED_TREE_ROOT": str(root), "ORO_PAIRED_ROOT": str(root), "ORO_PRIVATE_ROOT": str(root),
                    "PAIRED_TRACE_ROOTS": os.pathsep.join(str(root / p) for p in (
                        "tests", "notes/review-evidence", "notes/wesley-six-candidate-r4-assessment", "paired_replays"))})
        return env

    jobs = []
    for side in roots:
        for index, paths in enumerate(test_shards):
            jobs.append({"side": side, "kind": "pytest", "label": "shard-%d" % index, "paths": paths})
        for case in replay_ids:
            jobs.append({"side": side, "kind": "replay", "label": case})

    def execute(job):
        side, root = job["side"], roots[job["side"]]
        folder = output / side
        env = environment(side)
        temp = work / "tmp" / side / job["label"]
        temp.mkdir(parents=True)
        if job["kind"] == "pytest":
            env["PAIRED_TRACE_OUT"] = str(folder / (job["label"] + ".jsonl"))
            command = [sys.executable, "-m", "pytest", "-q", "-p", "pytest_paired_trace", "-p", "no:cacheprovider",
                       "--basetemp=" + str(temp), *job["paths"]]
        else:
            command = [sys.executable, "paired_replays/launch.py", job["label"], str(folder / (job["label"] + ".json"))]
            env["TMPDIR"] = str(temp)
        begin = time.monotonic()
        with (folder / (job["label"] + ".stdout")).open("xb") as out, (folder / (job["label"] + ".stderr")).open("xb") as err:
            try:
                result = subprocess.run(command, cwd=root, env=env, stdout=out, stderr=err, timeout=args.timeout)
                code, timed_out = result.returncode, False
            except subprocess.TimeoutExpired:
                code, timed_out = None, True
        return {**job, "command": command, "returncode": code, "timed_out": timed_out,
                "elapsed_seconds": round(time.monotonic() - begin, 3)}

    # Longest jobs first keeps the six workers busy.
    jobs.sort(key=lambda job: (job["kind"] != "pytest", job["label"], job["side"]))
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        ledger = list(pool.map(execute, jobs))
    stable = {side: {path: materialize.sha((roots[side] / path).read_bytes()) == row["sha256"]
                     for path, row in manifest["trees"][side]["sources"].items()} for side in roots}
    tests_after = {side: materialize.tree_digest(roots[side] / "tests") for side in roots}
    integrity = {"sources_stable": all(all(v.values()) for v in stable.values()), "per_source": stable,
                 "tests_digest_after": tests_after,
                 "tests_stable": all(row == manifest["shared_inputs"]["tests"] for row in tests_after.values())}
    with (output / "jobs.json").open("x") as handle:
        json.dump({"jobs": ledger, "integrity": integrity, "elapsed_seconds": round(time.time() - started, 3)},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    result = compare.compare_dirs(output / "control", output / "current", labels=("control", "current"))
    with (output / "comparison.json").open("x") as handle:
        json.dump(result, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    if not args.keep_trees:
        shutil.rmtree(work)
    summary = {"output": str(output), "elapsed_seconds": round(time.time() - started, 1),
               "jobs": len(ledger), "timeouts": sum(job["timed_out"] for job in ledger),
               "integrity": {k: integrity[k] for k in ("sources_stable", "tests_stable")},
               "summary": result["summary"]}
    print(json.dumps(summary, indent=1, sort_keys=True))
    return 0 if integrity["sources_stable"] and integrity["tests_stable"] and not result["summary"]["record_errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
