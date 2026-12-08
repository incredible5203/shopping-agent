"""Run the R18 paired native behavioral gate: control versus current (R17 tool copied; R18 paths/defaults).

Adapted from the R15 run_paired.py. Usage (from private/oro):
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python3 notes/six-candidate-r18-remediation/paired/run_paired.py OUTPUT_DIR --current-commit COMMIT \
      [--control-commit 55cb2d77 --control-artifact-commit b7662893 | --control-commit 4519e72f --control-artifact-commit e8bb2e5b | --control-commit 73beee99 --control-artifact-commit 497a90f0] \
      [--exclusions notes/six-candidate-r18-remediation/source-gate-exclusions.json | --allow-missing-exclusions] \
      [--tests tests/a.py ...] [--replays all|none|ID,ID] [--workers 8] [--shards-per-tree 4] [--timeout 2400]

Default selection mirrors notes/six-candidate-r18-remediation/run_source_suite.py:
every tests/test_*.py of the run-start snapshot, minus the node IDs listed in
source-gate-exclusions.json (passed as --deselect to each shard holding them).
That runner is not edited or imported for execution; its selection markers are
checked and its SHA-256 recorded, so a changed selection fails loudly here.
The default control is 55cb2d77 bound to the frozen R17 b7662893 artifacts.
OUTPUT_DIR (must not exist) receives only exclusive records; trees are
materialized under --work and removed afterwards unless --keep-trees. Exit
status reflects tool integrity only; behavior is reported in comparison.json.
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
import rawstore
from console import console_digest
from cases import CASES

DEFAULT_WORK = Path("/tmp/claude-1000/s/299790369037/scratchpad")
R17_RUNNER = REAL / "notes/six-candidate-r18-remediation/run_source_suite.py"  # R18 runner (name kept)
DEFAULT_EXCLUSIONS = REAL / "notes/six-candidate-r18-remediation/source-gate-exclusions.json"
R15_REPRESENTATIVE_TESTS = [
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


def r17_selection(tests_root: Path, exclusions_path: Path | None, allow_missing: bool):
    """Mirror the R18 run_source_suite.py (same selection as R17): every tests/test_*.py minus listed node exclusions."""
    runner = R17_RUNNER.read_text()
    for marker in ('Path("tests").glob("test_*.py")', '"source-gate-exclusions.json"', 'row["node"] for row in exclusions["nodes"]'):
        assert marker in runner, ("R17 source runner selection changed; update the mirror", marker)
    paths = sorted("tests/" + path.name for path in tests_root.glob("test_*.py"))
    record = {"runner": str(R17_RUNNER.relative_to(REAL)), "runner_sha256": sha(R17_RUNNER), "files": len(paths)}
    if exclusions_path is not None and exclusions_path.exists():
        data = exclusions_path.read_bytes()
        excluded = sorted({row["node"] for row in json.loads(data)["nodes"]})
        record.update(exclusions=str(exclusions_path), exclusions_sha256=hashlib.sha256(data).hexdigest(), excluded_nodes=excluded)
    else:
        assert allow_missing, "source-gate-exclusions.json is absent; pass --allow-missing-exclusions only for pre-creation validation"
        excluded = []
        record.update(exclusions=None, exclusions_note="exclusions file absent at run start (pre-creation validation); no nodes deselected", excluded_nodes=[])
    return paths, excluded, record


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
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--shards-per-tree", type=int, default=4)
    parser.add_argument("--exclusions", default=str(DEFAULT_EXCLUSIONS))
    parser.add_argument("--allow-missing-exclusions", action="store_true")
    parser.add_argument("--timeout", type=int, default=2400)
    parser.add_argument("--work", default=str(DEFAULT_WORK))
    parser.add_argument("--keep-trees", action="store_true")
    parser.add_argument("--control-commit", default=materialize.CONTROL_COMMIT)
    parser.add_argument("--control-artifact-commit", default=materialize.CONTROL_ARTIFACT_COMMIT,
                        help="commit whose six generated artifacts must equal the control sources; 'none' disables the binding")
    parser.add_argument("--current-commit", help="null/diagnostic mode: take current sources from this commit instead of the working tree")
    args = parser.parse_args()
    assert 1 <= args.workers <= 8, "at most eight parallel workers"
    mode = os.environ.get("ORO_PARITY_ARTIFACTS", "0")
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    work = Path(args.work).resolve() / ("paired-" + output.name + "-" + str(int(time.time())))
    started = time.time()
    artifact_commit = None if args.control_artifact_commit in ("", "none") else args.control_artifact_commit
    manifest = materialize.materialize(work, control_commit=args.control_commit, control_artifact_commit=artifact_commit,
                                       current_commit=args.current_commit)
    roots = {side: Path(manifest["trees"][side]["root"]) for side in ("control", "current")}
    excluded, selection_record = [], {"mode": "explicit"}
    if args.source_selection:
        tests = source_selection(REAL / args.source_selection, roots["current"] / "tests")
        selection_record = {"mode": "R14/R15-style runner literal list", "runner": args.source_selection}
    elif args.tests is not None:
        tests = args.tests
    else:
        tests, excluded, selection_record = r17_selection(roots["current"] / "tests", Path(args.exclusions) if args.exclusions else None,
                                                          args.allow_missing_exclusions)
        selection_record["mode"] = "R18 whole tests directory minus source-gate exclusions"
    missing = [p for p in tests if not (roots["current"] / p).is_file()]
    assert not missing, ("selected tests absent from snapshot", missing)
    replay_ids = [] if args.replays == "none" else sorted(CASES) if args.replays == "all" else args.replays.split(",")
    assert all(case in CASES for case in replay_ids), replay_ids
    test_shards = shard(tests, roots["current"], args.shards_per_tree)
    manifest.update({"selection": {"tests": tests, "shards": test_shards, "replays": replay_ids, "record": selection_record},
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
                        "tests", "notes/review-evidence", "notes/wesley-six-candidate-r4-assessment", "notes/submissions", "paired_replays"))})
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
            files = set(job["paths"])
            deselect = [arg for node in excluded if node.split("::", 1)[0] in files for arg in ("--deselect", node)]
            command = [sys.executable, "-m", "pytest", "-q", "-p", "pytest_paired_trace", "-p", "no:cacheprovider",
                       "--basetemp=" + str(temp), *job["paths"], *deselect]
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
    executed = {side: {json.loads(line)["node"] for path in (output / side).glob("*.jsonl")
                       for line in path.read_text(encoding="utf-8").splitlines() if '"kind": "node"' in line}
                for side in roots}
    leaked = sorted(set(excluded) & (executed["control"] | executed["current"]))
    integrity = {"excluded_nodes_executed": leaked, "excluded_nodes": len(excluded),
                 "sources_stable": all(all(v.values()) for v in stable.values()), "per_source": stable,
                 "tests_digest_after": tests_after,
                 "tests_stable": all(row == manifest["shared_inputs"]["tests"] for row in tests_after.values())}
    with (output / "jobs.json").open("x") as handle:
        json.dump({"jobs": ledger, "integrity": integrity, "elapsed_seconds": round(time.time() - started, 3)},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    result = compare.compare_dirs(output / "control", output / "current", labels=("control", "current"))
    consoles = {}
    for case in replay_ids:
        digests = {side: console_digest((output / side / (case + ".stdout")).read_text(errors="replace")) for side in roots}
        consoles[case] = {"control": digests["control"], "current": digests["current"], "changed": digests["control"] != digests["current"]}
    result["replay_console"] = {"note": "normalized stdout digests; an adjudication aid, never a success criterion",
                                "changed": sorted(case for case, row in consoles.items() if row["changed"]), "cases": consoles}
    result["summary"]["replay_console_changed"] = len(result["replay_console"]["changed"])
    with (output / "comparison.json").open("x") as handle:
        json.dump(result, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    # Raw traces/logs are stored as deterministic lossless gzip after comparison;
    # uncompressed SHA-256 per file is recorded (compare.py reads either form).
    storage = {side: {path.name: rawstore.compress(path) for path in sorted((output / side).iterdir())
                      if path.suffix in (".jsonl", ".json", ".stdout", ".stderr")} for side in roots}
    with (output / "raw-storage.json").open("x") as handle:
        json.dump(storage, handle, indent=1, sort_keys=True)
        handle.write("\n")
    if not args.keep_trees:
        shutil.rmtree(work)
    summary = {"output": str(output), "elapsed_seconds": round(time.time() - started, 1),
               "jobs": len(ledger), "timeouts": sum(job["timed_out"] for job in ledger),
               "integrity": {k: integrity[k] for k in ("sources_stable", "tests_stable")},
               "summary": result["summary"]}
    print(json.dumps(summary, indent=1, sort_keys=True))
    return 0 if integrity["sources_stable"] and integrity["tests_stable"] and not leaked and not result["summary"]["record_errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
