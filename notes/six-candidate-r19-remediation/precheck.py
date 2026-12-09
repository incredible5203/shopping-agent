"""R19 fast pre-check for the X family (R19 plan section 6.3; standing instruction).

One command, run after every X engine change, on a stable snapshot of the
sources (about 20 minutes):

1. the whole `tests/` directory in six shards, in source mode, minus the
   evidenced R18 source-gate exclusions (R18 `run_source_suite.py`); this
   includes the R19 offline real-output gate, the mixed-world set, the
   adversarial actor gate (129 episodes per engine whose model chooses world
   actions), the honest 30-goal clean-path runs and the unsafe real-output
   scans, which are also reported separately from the shard JUnit results;
   then, reported only (never a failure), the guard precision on real output
   (`tests/r19_guard_precision.py`, written to `guard-precision.json` in the
   output folder): per engine, refused finish proposals that would have
   scored 1 against 0, the last-refused-model-proposal counterfactual and the
   first blocking decision of every failed recorded episode;
2. the development matrix against the bound R17 control rerun: an X engine
   may not lose a completion the control has;
3. the structure snapshot of every pair among the active X agents and of each
   X agent against every fork (`forks/*/dist/agent.py`): fails on any
   identical normalised function, and on any shared long text (a string
   constant of at least 60 characters, whitespace-normalised, present in both
   files), that is not in the frozen baseline (`structure-baseline.json`);
   it reports Jaccard and prompt similarity.

A lock file (`.precheck.lock`, naming the owning session, host, pid and
start) prevents two pre-checks on one checkout; long runs may be started
detached (`nohup ... &`) and read from the output folder. The X sources are
hashed at the start and the end; a change during the run fails the
pre-check.

Usage (from private/oro):
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \\
    python3 notes/six-candidate-r19-remediation/precheck.py <OUTPUT-DIR> [--session NAME]
    python3 notes/six-candidate-r19-remediation/precheck.py --baseline   # write structure-baseline.json
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCK = HERE / ".precheck.lock"
BASELINE = HERE / "structure-baseline.json"
SOURCE_SUITE = ROOT / "notes/six-candidate-r18-remediation/run_source_suite.py"
MATRIX = ROOT / "notes/six-candidate-specialization-update/development_matrix.py"
MATRIX_CONTROL = ROOT / "notes/six-candidate-r18-remediation/matrix-control-results.json"
X_SOURCES = {   # slot -> source; X2 joins when its source exists
    "X0": ROOT / "implementations/mixed_adaptive/agent.py",
    "X1": ROOT / "implementations/mixed_adaptive/alternate.py",
    "X2": ROOT / "implementations/mixed_adaptive/x2.py",
}
REPORTED_FILES = {   # separately reported subsets of the whole-suite run
    "real_output_gate": "tests/test_six_candidate_r19_real_output_gate.py",
    "mixed_worlds": "tests/test_six_candidate_r19_mixed_worlds.py",
    "r18_real_output_replay": "tests/test_six_candidate_r18_real_output_replay.py",
    "r18_mixed_acceptance": "tests/test_six_candidate_r18_mixed_acceptance.py",
    "adversarial_actor": "tests/test_six_candidate_r19_adversarial_actor.py",
}
GUARD_PRECISION = ROOT / "tests/r19_guard_precision.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def active_sources():
    return {slot: path for slot, path in X_SOURCES.items() if path.exists()}


def forks():
    return {"fork:" + path.parents[1].name: path for path in sorted((ROOT / "forks").glob("*/dist/agent.py"))}


LONG_TEXT = 60


def long_texts(path):
    import ast
    tree = ast.parse(path.read_bytes().decode("utf-8"))
    return {" ".join(node.value.split()) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(" ".join(node.value.split())) >= LONG_TEXT}


def structure(sources):
    sys.path.insert(0, str(ROOT))
    import candidate_structure as C
    rows = [{"artifact": str(path.relative_to(ROOT)), "family": "x" if slot.startswith("X") else "fork", "slot": slot}
            for slot, path in sources.items()]
    audit = C.audit(rows, ROOT)
    texts = {slot: long_texts(path) for slot, path in sources.items()}
    pairs = {}
    for pair in audit["pairs"]:
        left, right = pair["left"].split(".", 1)[1], pair["right"].split(".", 1)[1]
        if left.startswith("fork:") and right.startswith("fork:"):
            continue
        pairs[left + "|" + right] = {
            "structural_jaccard": pair["structural_jaccard"],
            "identical_normalized_function_pairs": pair["identical_normalized_function_pairs"],
            "identical_function_examples": pair["identical_function_examples"],
            "prompt_word_shingle_jaccard": pair["prompt_word_shingle_jaccard"],
            "shared_long_text": sorted(texts[left] & texts[right])}
    return pairs


def write_baseline():
    sources = {**active_sources(), **forks()}
    record = {"written_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "sources": {slot: {"path": str(path.relative_to(ROOT)), "sha256": sha(path)} for slot, path in sources.items()},
              "pairs": structure(sources)}
    BASELINE.write_text(json.dumps(record, indent=1) + "\n")
    print(json.dumps({"baseline": str(BASELINE), "pairs": len(record["pairs"])}))


def junit_outcomes(folder):
    outcomes = {}
    for xml in sorted(folder.glob("shard-*.xml")):
        for case in ET.parse(xml).getroot().iter("testcase"):
            path = case.get("file") or case.get("classname", "").replace(".", "/") + ".py"
            state = "failed" if case.find("failure") is not None else "error" if case.find("error") is not None else \
                "skipped" if case.find("skipped") is not None else "passed"
            outcomes.setdefault(path, {}).setdefault(state, 0)
            outcomes[path][state] += 1
    return outcomes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", nargs="?")
    parser.add_argument("--session", default=os.environ.get("USER", "unknown"))
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    if args.baseline:
        write_baseline()
        return
    assert os.environ.get("ORO_PARITY_ARTIFACTS") == "0", "run in source mode"
    if LOCK.exists():
        held = json.loads(LOCK.read_text())
        alive = held.get("host") == socket.gethostname() and Path(f"/proc/{held.get('pid')}").exists()
        if alive:
            raise SystemExit(f"pre-check already running: {held}")
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    LOCK.write_text(json.dumps({"session": args.session, "host": socket.gethostname(), "pid": os.getpid(),
                                "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                                "output": str(output)}) + "\n")
    report = {"started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "head": subprocess.check_output(["git", "-c", "safe.directory=" + str(ROOT), "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()}
    try:
        sources = active_sources()
        report["sources_before"] = {slot: sha(path) for slot, path in sources.items()}
        failures = []
        # 1. whole tests directory
        suite = subprocess.run([sys.executable, str(SOURCE_SUITE), str(output / "source-suite")], cwd=ROOT,
                               capture_output=True, text=True)
        (output / "source-suite.log").write_text(suite.stdout + suite.stderr)
        summary = json.loads((output / "source-suite" / "suite.json").read_text()) if (output / "source-suite" / "suite.json").exists() else {}
        report["source_suite"] = {"returncode": suite.returncode, "counts": summary.get("counts")}
        outcomes = junit_outcomes(output / "source-suite")
        report["reported_subsets"] = {name: outcomes.get(path) for name, path in REPORTED_FILES.items()}
        if suite.returncode != 0 or (summary.get("counts") or {}).get("failures") or (summary.get("counts") or {}).get("errors"):
            failures.append("source suite")
        # 1b. guard precision on real output: a report, never a failure
        precision_out = output / "guard-precision.json"
        precision = subprocess.run([sys.executable, str(GUARD_PRECISION), str(precision_out)], cwd=ROOT,
                                   capture_output=True, text=True)
        (output / "guard-precision.log").write_text(precision.stdout + precision.stderr)
        report["guard_precision"] = {"returncode": precision.returncode, "report": str(precision_out),
                                     "table": [line for line in precision.stdout.splitlines() if not line.startswith("{")]}
        try:
            slots = json.loads(precision_out.read_text())["slots"]
            report["guard_precision"]["slots"] = {
                slot: ({"episodes": row["episodes"], "correct": row["correct"],
                        "refused_finish_proposals": row["refused_finish_proposals"],
                        "last_refused_model_proposal": row["last_refused_model_proposal"],
                        "first_blocking_decision": row["first_blocking_decision"]["counts"]}
                       if row["instrumented"] else {"episodes": row["episodes"], "status": row["status"]})
                for slot, row in slots.items()}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            report["guard_precision"]["summary_error"] = repr(exc)[:300]
        # 2. development matrix against the bound control
        matrix_out = output / "matrix-results.json"
        matrix = subprocess.run([sys.executable, str(MATRIX), "--output", str(matrix_out)], cwd=ROOT, capture_output=True, text=True)
        lost = []
        if matrix.returncode == 0 and matrix_out.exists():
            control = {(r["candidate"], r["case"]): r for r in json.loads(MATRIX_CONTROL.read_text())["results"]}
            for row in json.loads(matrix_out.read_text())["results"]:
                if row["candidate"] in {"X0", "X1"} and control[(row["candidate"], row["case"])]["correct_completion"] and not row["correct_completion"]:
                    lost.append([row["candidate"], row["case"]])
            report["matrix"] = {"lost_completions": lost, "correct": {slot: sum(r["correct_completion"] for r in json.loads(matrix_out.read_text())["results"] if r["candidate"] == slot) for slot in ("X0", "X1")}}
        else:
            report["matrix"] = {"returncode": matrix.returncode, "stderr": matrix.stderr[-2000:]}
            failures.append("matrix run")
        if lost:
            failures.append("matrix lost completions")
        # 3. structure snapshot
        baseline = json.loads(BASELINE.read_text()) if BASELINE.exists() else {"pairs": {}}
        pairs = structure({**sources, **forks()})
        new_identical = {}
        for key, pair in pairs.items():
            before = {json.dumps(example, sort_keys=True) for example in baseline["pairs"].get(key, {}).get("identical_function_examples", [])}
            count_before = baseline["pairs"].get(key, {}).get("identical_normalized_function_pairs", 0)
            fresh = [example for example in pair["identical_function_examples"] if json.dumps(example, sort_keys=True) not in before]
            if pair["identical_normalized_function_pairs"] > count_before or fresh:
                new_identical[key] = {"count": pair["identical_normalized_function_pairs"], "baseline": count_before, "examples": fresh}
        new_text = {key: sorted(set(pair["shared_long_text"]) - set(baseline["pairs"].get(key, {}).get("shared_long_text", [])))
                    for key, pair in pairs.items()}
        new_text = {key: value for key, value in new_text.items() if value}
        report["structure"] = {"pairs": pairs, "new_identical": new_identical, "new_shared_long_text": new_text}
        if new_identical:
            failures.append("new identical normalised functions")
        if new_text:
            failures.append("new shared long text")
        report["sources_after"] = {slot: sha(path) for slot, path in active_sources().items()}
        if report["sources_after"] != report["sources_before"]:
            failures.append("X sources changed during the pre-check")
        report["failures"] = failures
        report["clean"] = not failures
    finally:
        report["finished_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        (output / "precheck.json").write_text(json.dumps(report, indent=1) + "\n")
        if LOCK.exists() and json.loads(LOCK.read_text()).get("pid") == os.getpid():
            LOCK.unlink()
    print(json.dumps({"clean": report.get("clean"), "failures": report.get("failures"),
                      "suite": report.get("source_suite", {}).get("counts"), "report": str(output / "precheck.json")}))
    raise SystemExit(0 if report.get("clean") else 1)


if __name__ == "__main__":
    main()
