"""Paired historical driver gate (update-plan gate 4): control 62b7640 versus current.

Usage (from private/oro):
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python3 notes/six-candidate-r15-remediation/paired/run_paired_historical.py OUTPUT_DIR \
      [--workers 8] [--timeout 90] [--select REGEX] [--limit N] [--current-commit COMMIT] [--work DIR] [--keep-trees]

Inventory and argument sets come from the unmodified, imported
notes/six-candidate-r15-remediation/historical_replay.py (`classify`,
`argument_sets`, `outcome`). Each driver invocation runs once in the control
tree and once in the current tree through replays/historical_paired_child.py,
which applies the unmodified R15 historical_child.py quarantine with its roots
rebound to the tree. Restorers/aggregate writers and helpers are never run
(they are not `driver` entries). Archived probes are never mutated: trees hold
adapted copies (absolute-root routing plus the recorded pin rules only).

Per side the R14-style process outcome is retained (process_completed,
diagnostic assertion, missing fixture, arguments/context, blocked effect,
execution error, bounded_timeout). Traced episodes are compared with
compare.py's categories. Exit status and console text never establish success;
console-only invocations are reported as such. OUTPUT_DIR must not exist.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REMEDIATION = HERE.parent
REAL = HERE.parents[2]
SCRATCH = Path("/tmp/claude-1000/s/299790369037/scratchpad")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REMEDIATION))
import compare
import historical_replay as H
import materialize
import rawstore

# Reviewer-identified completion-loss families (R15 reviews and assessments).
# Each pattern matches an archive-relative driver path; `kind` records how the
# reviewer characterised it. Tags only prioritise adjudication; they decide nothing.
TAGS = {
    "wesley-q12-m0-selected-loss-recovery": {
        "kind": "reviewer_completion_loss",
        "source": "miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r13.md §2.5 (q12: M0 v15 bought correct h2-b, v18 stops); MULTI assessment 'Wesley q12'; feedback 'Wesley q12'",
        "patterns": [r"wesley-probes/round(7|8|10)-[0-9a-f]+/multi/q12_end_to_end\.py$",
                     r"wesley-probes/round(7|8|10)-[0-9a-f]+/multi/q12b_tf6_fallback\.py$"],
        "note": "Wesley's round-19 rerun output is rerun-round18/multi/q12_end_to_end.out; the newest archived script copy is round10-06c1461.",
    },
    "kevin-r15-m1-f1-tf6-completion-loss": {
        "kind": "reviewer_completion_loss_missed_by_r14_audit",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r15.md §2.2-2.3 (r11 M1 exp5 6/9, exp5b 9/9, exp1_tf6 case 3; historical-replay-final-3/0030 labelled process_completed); feedback 'Process changes'",
        "patterns": [r"kevin-probes/r11-7a65782/M1/exp5_latency\.py$", r"kevin-probes/r11-7a65782/M1/exp5b_latency\.py$",
                     r"kevin-probes/r11-7a65782/M1/exp1_tf6\.py$",
                     r"kevin-probes/r15-62b7640/review-multi/liveness/exp5_both_engines\.py$",
                     r"kevin-probes/r15-62b7640/review-multi/liveness/exp1_case3_cause\.py$"],
    },
    "kevin-r15-f1-trigger-wording": {
        "kind": "reviewer_completion_loss",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r15.md M-N7 'Regressed overall' (r14 p10 and fresh trigger variants) and F1",
        "patterns": [r"kevin-probes/r14-5963aa9/review-multi/p10_trigger_wording\.py$",
                     r"kevin-probes/r15-62b7640/review-multi/tf6/trigger_variants\.py$"],
    },
    "kevin-r15-f2-objective-false-stops": {
        "kind": "reviewer_completion_loss",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r15.md F2 (incidental cheapest 11/12 -> 0/12; honest lowest total 11/18 -> 5/18), money/p_objective.out",
        "patterns": [r"kevin-probes/r15-62b7640/review-multi/money/p_objective\.py$",
                     r"kevin-probes/r15-62b7640/review-multi/money/p_cheapest_topk\.py$"],
    },
    "kevin-r15-s-n5-checkout-wording": {
        "kind": "reviewer_completion_loss",
        "source": "miners/01_single_precision/REVIEW_Kevin_six_candidates_r15.md S-N3(r14)/S-N5 'One loss: Complete the order using the cart contents.' (r15_wording.out)",
        "patterns": [r"kevin-probes/r15-62b7640/review-single/probes/r15_wording\.py$"],
    },
    "wesley-q05-2-budget-revision-loss": {
        "kind": "reviewer_completion_loss",
        "source": "miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r13.md §2.5 (q05.2: v15 bought B, v18 asks with raw structures and stops)",
        "patterns": [r"wesley-probes/round(7|8|10)-[0-9a-f]+/multi/q05_budget_conditions\.py$"],
    },
    "wesley-r19-strict-money-regression": {
        "kind": "reviewer_completion_loss",
        "source": "Kevin MULTI R15 §'Wesley's r13 finds a strict-money regression: 7 strict phrases now need a money question, natural answers complete 0/9'; Wesley R13 §2.3",
        "patterns": [r"wesley-probes/round19-62b7640/multi/r19_m6_money_recovery\.py$"],
    },
    "wesley-m4-followup-approvals-not-counted": {
        "kind": "reviewer_noted_not_counted",
        "source": "miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r13.md §2.5 (r15_m4/r16_m4: four approvals lost under 'Please drop <whole approval>'; reviewer: not counted)",
        "patterns": [r"wesley-probes/round15-5ae4be8/multi/r15_m4_followup_variants\.py$",
                     r"wesley-probes/round16-9130718/multi/r16_m4_followup_variants\.py$"],
    },
    "wesley-q04-e-former-order-judged-fix": {
        "kind": "reviewer_judged_fix_contrast",
        "source": "miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r13.md §2.5 (q04 E: v15 bought A with omitted objective; v18 stops at compile; reviewer: Fix)",
        "patterns": [r"wesley-probes/round(7|8|10)-[0-9a-f]+/multi/q04_before_cart\.py$"],
    },
}


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tags_for(relative: str) -> list[str]:
    archive_relative = relative.split("notes/review-evidence/", 1)[-1]
    return sorted(name for name, row in TAGS.items() if any(re.search(p, archive_relative) for p in row["patterns"]))


def inventory():
    entries, jobs = [], []
    for path in sorted(H.ARCHIVE.rglob("*.py")):
        kind, reason = H.classify(path)
        relative = str(path.relative_to(H.ROOT))
        entries.append({"path": relative, "sha256": sha_bytes(path.read_bytes()), "kind": kind, "reason": reason,
                        "argument_sets": H.argument_sets(path) if kind == "driver" else []})
        if kind == "driver":
            jobs.extend({"script": relative, "arguments": values} for values in H.argument_sets(path))
    return entries, jobs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--grace", type=int, default=10)
    parser.add_argument("--select", help="regex on archive-relative script path (subset runs)")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--current-commit")
    parser.add_argument("--work", default=str(SCRATCH))
    parser.add_argument("--keep-trees", action="store_true")
    args = parser.parse_args()
    assert 1 <= args.workers <= 8, "at most eight workers"
    output = Path(args.output).resolve()
    assert output.is_relative_to(HERE) or output.is_relative_to(SCRATCH), "outputs belong under paired/ or the scratchpad"
    output.mkdir(parents=True, exist_ok=False)
    started = time.time()
    entries, all_jobs = inventory()
    jobs = [job for job in all_jobs if not args.select or re.search(args.select, job["script"])]
    if args.limit is not None:
        jobs = jobs[:args.limit]
    for index, job in enumerate(all_jobs):
        job["inventory_index"] = index
    work = Path(args.work).resolve() / ("paired-historical-" + output.name + "-" + str(int(time.time())))
    manifest = materialize.materialize(work, current_commit=args.current_commit)
    snapshot = work / "historical_child.py"
    shutil.copy2(REMEDIATION / "historical_child.py", snapshot)
    roots = {side: Path(manifest["trees"][side]["root"]) for side in ("control", "current")}
    adapted = {row["path"]: row for row in manifest["adaptations"]}
    mode = os.environ.get("ORO_PARITY_ARTIFACTS", "0")
    manifest.update({
        "historical": {
            "historical_replay_sha256": sha_bytes((REMEDIATION / "historical_replay.py").read_bytes()),
            "historical_child_sha256": sha_bytes(snapshot.read_bytes()),
            "paired_child_sha256": sha_bytes((HERE / "replays/historical_paired_child.py").read_bytes()),
            "archive_entries": len(entries),
            "classification_counts": dict(Counter(row["kind"] for row in entries)),
            "driver_files": sum(row["kind"] == "driver" for row in entries),
            "catalogued_invocations": len(all_jobs), "selected_invocations": len(jobs),
            "select": args.select, "limit": args.limit, "timeout_seconds": args.timeout,
            "grace_seconds": args.grace, "workers": args.workers},
        "environment": {"ORO_PARITY_ARTIFACTS": mode, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"},
        "tags": TAGS,
        "tool_sha256": {path.name: sha_bytes(path.read_bytes()) for path in sorted(HERE.glob("*.py"))}
        | {"replays/" + path.name: sha_bytes(path.read_bytes()) for path in sorted((HERE / "replays").glob("*.py"))},
    })
    with (output / "manifest.json").open("x") as handle:
        json.dump({"inventory": entries, **manifest}, handle, indent=1, sort_keys=True)
        handle.write("\n")
    for side in roots:
        (output / side).mkdir()

    def environment(side, temp, trace):
        root = roots[side]
        env = {key: value for key, value in os.environ.items()
               if key not in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN", "PROBE_RESULTS_DIR")}
        env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "ORO_PARITY_ARTIFACTS": mode,
                    "PYTHONPATH": os.pathsep.join(["/tmp/oro-private-test-deps", str(root / "paired_replays")]),
                    "PAIRED_TREE_ROOT": str(root), "ORO_PAIRED_ROOT": str(root), "ORO_PRIVATE_ROOT": str(root),
                    "PAIRED_HISTORICAL_CHILD": str(snapshot), "PAIRED_TRACE_OUT": str(trace),
                    "ORO_REPLAY_TEMP_PARENT": str(temp),
                    "PAIRED_TRACE_ROOTS": os.pathsep.join(str(root / p) for p in (
                        "tests", "notes/review-evidence", "notes/wesley-six-candidate-r4-assessment", "paired_replays"))})
        return env

    def execute(task):
        job, side = task
        stem = "%04d" % job["inventory_index"]
        folder, root = output / side, roots[side]
        temp = work / "tmp" / side / stem
        temp.mkdir(parents=True)
        trace = folder / (stem + ".trace.json")
        command = [sys.executable, str(root / "paired_replays/historical_paired_child.py"),
                   str(root / job["script"]), *job["arguments"]]
        begin = time.monotonic()
        timed_out = False
        with (folder / (stem + ".stdout")).open("xb") as out, (folder / (stem + ".stderr")).open("xb") as err:
            process = subprocess.Popen(command, cwd=root, env=environment(side, temp, trace), stdout=out, stderr=err,
                                       start_new_session=True)
            try:
                code = process.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                process.send_signal(signal.SIGTERM)
                try:
                    process.wait(timeout=args.grace)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                code = None
        shutil.rmtree(temp, ignore_errors=True)
        raw = (folder / (stem + ".stdout")).read_text(errors="replace") + (folder / (stem + ".stderr")).read_text(errors="replace")
        traced = None
        if trace.exists() and trace.stat().st_size:
            traced = json.loads(trace.read_text(encoding="utf-8").splitlines()[0])
        # Raw records are stored as deterministic lossless gzip; hashes are of the uncompressed bytes.
        stored = {kind: rawstore.compress(folder / (stem + "." + kind))
                  for kind in ("stdout", "stderr", "trace.json") if (folder / (stem + "." + kind)).exists()}
        return {"side": side, "returncode": code, "timed_out": timed_out,
                "process_outcome": "bounded_timeout" if timed_out else H.outcome(code, raw),
                "elapsed_seconds": round(time.monotonic() - begin, 3),
                "stdout_sha256": stored["stdout"]["sha256"], "stderr_sha256": stored["stderr"]["sha256"],
                "raw_storage": stored,
                "trace_status": traced["status"] if traced else "missing",
                "episodes": len(traced["episodes"]) if traced else 0, "command": command}

    # Interleave sides so each pair runs under similar load.
    tasks = [(job, side) for job in jobs for side in ("control", "current")]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(execute, tasks))
    by_job = {}
    for (job, side), result in zip(tasks, results):
        by_job.setdefault(job["inventory_index"], {})[side] = result

    records, summary = [], {"process_outcomes": {"control": Counter(), "current": Counter()},
                            "process_outcome_pairs": Counter(), "trace": Counter(), "categories": Counter(),
                            "episode_categories": Counter()}
    for job in jobs:
        index = job["inventory_index"]
        stem = "%04d" % index
        pair = by_job[index]
        key = "historical::%s::%s::%s" % (stem, job["script"], " ".join(job["arguments"]))
        loaded = {}
        for side in ("control", "current"):
            text = rawstore.read_text(output / side / (stem + ".trace.json"), errors="strict")
            loaded[side] = json.loads(text.splitlines()[0]) if text.strip() else None
        traced = any(pair[s]["episodes"] for s in pair)
        partial = any(pair[s]["timed_out"] or pair[s]["trace_status"] != "complete" for s in pair)
        outcome_changed = pair["control"]["process_outcome"] != pair["current"]["process_outcome"]
        detail = None
        if partial:
            category = "timeout_or_incomplete_trace_context"
        elif not traced:
            category = "console_only_process_outcome_change" if outcome_changed else "console_only_same_process_outcome"
        else:
            nodes = {side: {key: {"outcome": None, "failure_text": None, "episodes": loaded[side]["episodes"]}}
                     for side in ("control", "current")}
            node_summary, changed = compare.compare_nodes(nodes["control"], nodes["current"], ("control", "current"))
            for name, count in node_summary["episodes"].items():
                summary["episode_categories"][name] += count
            detail = changed.get(key)
            category = "identical" if detail is None and not outcome_changed else \
                "process_outcome_change_only" if detail is None else "changed"
        script_path = job["script"]
        record = {"index": index, "key": key, "script": script_path, "arguments": job["arguments"],
                  "original_script_sha256": next(row["sha256"] for row in entries if row["path"] == script_path),
                  "executed_script_sha256": adapted[script_path]["adapted_sha256"] if script_path in adapted
                  and adapted[script_path]["status"] == "adapted" else next(row["sha256"] for row in entries if row["path"] == script_path),
                  "adapted": script_path in adapted and adapted[script_path]["status"] == "adapted",
                  "tags": tags_for(script_path), "traced": traced, "category": category,
                  "adjudication_required": category not in ("identical", "console_only_same_process_outcome"),
                  "sides": pair, "comparison": detail}
        records.append(record)
        for side in ("control", "current"):
            summary["process_outcomes"][side][pair[side]["process_outcome"]] += 1
        summary["process_outcome_pairs"][pair["control"]["process_outcome"] + " -> " + pair["current"]["process_outcome"]] += 1
        summary["trace"]["traced" if traced else "console_only"] += 1
        summary["categories"][category] += 1
    tagged = [{"index": r["index"], "script": r["script"], "arguments": r["arguments"], "tags": r["tags"],
               "category": r["category"], "traced": r["traced"],
               "process_outcomes": [r["sides"]["control"]["process_outcome"], r["sides"]["current"]["process_outcome"]],
               "episodes": [r["sides"]["control"]["episodes"], r["sides"]["current"]["episodes"]]}
              for r in records if r["tags"]]
    stable = {side: all(materialize.sha((roots[side] / path).read_bytes()) == row["sha256"]
                        for path, row in manifest["trees"][side]["sources"].items()) for side in roots}
    report = {
        "scope": "Paired historical diagnostic: process outcomes per side plus normalized traced-episode comparison. "
                 "Not an official score; exit status and console text never establish success.",
        "summary": {key: dict(value) if isinstance(value, Counter) else {k: dict(v) for k, v in value.items()}
                    for key, value in summary.items()},
        "invocations": len(records), "catalogued_invocations": len(all_jobs),
        "complete_inventory_attempted": len(records) == len(all_jobs),
        "sources_stable": stable, "elapsed_seconds": round(time.time() - started, 1),
        "tagged_invocations": tagged, "records": records,
    }
    with (output / "comparison.json").open("x") as handle:
        json.dump(report, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    if not args.keep_trees:
        shutil.rmtree(work)
    print(json.dumps({key: report[key] for key in ("summary", "invocations", "catalogued_invocations",
                                                   "complete_inventory_attempted", "sources_stable", "elapsed_seconds")}
                     | {"tagged": len(tagged)}, indent=1, sort_keys=True))
    return 0 if all(stable.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
