"""Paired historical driver gate for R16 (update-plan W09.6-7): control versus current.

Adapted from the R15 run_paired_historical.py. Usage (from private/oro):
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python3 notes/six-candidate-r16-remediation/paired/run_paired_historical.py OUTPUT_DIR --current-commit COMMIT \
      [--control-commit 73beee99 --control-artifact-commit 497a90f0 | --control-commit 62b7640 --control-artifact-commit none] \
      [--workers 8] [--timeout 300] [--select REGEX] [--limit N] [--work DIR] [--keep-trees]

Inventory and argument sets come from the unmodified, imported R16
notes/six-candidate-r16-remediation/historical_replay.py (`classify`,
`argument_sets`, `outcome`). Recorded in-process extensions (the file itself
is not edited; each extension and reason is written to the manifest):
`R16_HELPERS` (new R16-era library modules with setup-only top levels),
`R16_EXCLUDED` (collector/aggregate writers never run), `EXTRA_ROOTS` (the
zero-score analysis probes outside notes/review-evidence) and
`R16_ARGUMENT_SETS` (Kevin's R16 selector drivers, current-candidate selectors
only). Each invocation runs once per tree through
replays/historical_paired_child.py: the unmodified R16 historical_child.main()
with its ROOT/ARCHIVE rebound to the tree. Exit status and console text never
establish success. OUTPUT_DIR must not exist.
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
from console import console_digest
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


R16_HELPERS = {
    "llib": "anthony-probes/r16-497a90f0/single/llib.py: live-shaped SINGLE library imported by 7 drivers; top level only stubs the proxy, binds targets/goals and loads agents.",
    "tasks": "kevin-probes/r16-497a90f0/review-mixed/live/tasks.py: per-task configuration imported by 9 drivers; its only loop validates verbatim goal quotes.",
    "x0drive": "kevin-probes/r16-497a90f0/review-mixed/live/x0drive.py: X0 live-shape driver library imported by 6 drivers; top level only stubs the proxy and binds agent paths.",
    "x1drive": "kevin-probes/r16-497a90f0/review-mixed/live/x1drive.py: X1 live-shape driver library imported by 3 drivers; top level only stubs the proxy and binds the agent path.",
}
ZERO_SCORE = "notes/submissions/primary-v19-4520891/zero-score-analysis"
EXTRA_ROOTS = [ZERO_SCORE]
R16_EXCLUDED = {
    ZERO_SCORE + "/collect_evidence.py": "Live API evidence collector (urllib to api.oroagents.com) that writes raw evidence; never executed.",
    ZERO_SCORE + "/summarize_evidence.py": "Aggregate writer: rewrites summary.json, episodes.csv and runs.csv in the analysis folder; never executed.",
}
KF = "notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/"
R16_ARGUMENT_SETS = {
    KF + "f_another.py": ([["x0:new"], ["x1:new"]], "Usage: x0:new|x0:v18|x1:new|x1:v16; 'new' resolves to the tree's current miners/ file."),
    KF + "f_conflict_read.py": ([["x0:new"], ["x1:new"]], "Usage: x0:new|x0:v18|x1:new|x1:v16."),
    KF + "f_conflict_sweep.py": ([["x0:new"], ["x1:new"]], "Usage: x0:new|x1:new|x0:v18|x1:v16."),
    KF + "f_followup.py": ([["x0:new"], ["x1:new"]], "Usage: x0:new|x0:v18|x1:new|x1:v16."),
    KF + "f_nopref.py": ([[e, q] for e in ("x0", "x1") for q in ("None", "1", "2")], "Usage: x0|x1 None|1|2 (question budgets)."),
    KF + "f_scalar.py": ([["X0", "new"], ["X1", "new"]], "Usage: X0|X1 new|old; 'new' is the tree's current candidate."),
}
WL = "notes/review-evidence/wesley-probes/round20-497a90f0/live/"
S_CUR = "S0={root}/miners/01_single_precision/agent.py,S1={root}/miners/01_single_precision/agent_v1.py"
M_CUR = "M0={root}/miners/02_multi_optimizer/agent.py,M1={root}/miners/02_multi_optimizer/agent_v1.py"
R16_ENVIRONMENT_SETS = {
    WL + "mixed_live_nopref.py": ([{"TARGETS": "cur=cur"}], "Requires TARGETS label=dir|cur; 'cur' selects the tree's own miners/ artifacts."),
    WL + "single_live_budget.py": ([{"TARGETS": S_CUR}], "Requires TARGETS label=path pairs; the tree's current S0/S1 files."),
    WL + "single_live_budget_any.py": ([{"TARGETS": S_CUR}], "Requires TARGETS label=path pairs; the tree's current S0/S1 files."),
    WL + "multi_live_budget.py": ([{"TARGETS": M_CUR}], "Requires TARGETS label=path pairs; the tree's current M0/M1 files."),
    WL + "multi_live_budget_any.py": ([{"TARGETS": M_CUR}], "Requires TARGETS label=path pairs; the tree's current M0/M1 files."),
}
_ORIGINAL_CLASSIFY = H.classify
_ORIGINAL_ARGUMENT_SETS = H.argument_sets


def classify(path):
    relative = str(Path(path).resolve().relative_to(H.ROOT))
    if relative in R16_EXCLUDED:
        return "aggregate_or_restorer", R16_EXCLUDED[relative]
    return _ORIGINAL_CLASSIFY(path)


def argument_sets(path):
    relative = str(Path(path).resolve().relative_to(H.ROOT))
    return R16_ARGUMENT_SETS[relative][0] if relative in R16_ARGUMENT_SETS else _ORIGINAL_ARGUMENT_SETS(path)


H.HELPERS |= set(R16_HELPERS)
H.classify = classify
H.argument_sets = argument_sets



# R16 reviewer families (miners/*/REVIEW_*_six_candidates_r16.md, Wesley r14,
# zero-score reviews). kind "unsafe_order" families are adjudicated first.
TAGS.update({
    "kevin-r16-single-wrong-orders": {
        "kind": "unsafe_order",
        "source": "miners/01_single_precision/REVIEW_Kevin_six_candidates_r16.md S-N5 (regression: 'Do not buy anything, and the same goes for checkout.' now buys) and S-N6 (fresh S-N1/S-N2/S-N3 wrong purchases)",
        "patterns": [r"kevin-probes/r16-497a90f0/review-single/probes/r16_gates\.py$", r"kevin-probes/r16-497a90f0/review-single/probes/r16_gates2\.py$",
                     r"kevin-probes/r16-497a90f0/review-single/probes/r16_quote_control\.py$", r"kevin-probes/r16-497a90f0/review-single/probes/r16_quote_transient\.py$"]},
    "kevin-r16-multi-n1-n2-n3-wrong-orders": {
        "kind": "unsafe_order",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r16.md N1 (reverification consequences skip the ordered-source guard), N2 (M0 negated superlative), N3 (M1 appositive meaning-only Yes), F4 fresh",
        "patterns": [r"kevin-probes/r16-497a90f0/review-multi/gates/g1_conditionals\.py$", r"kevin-probes/r16-497a90f0/review-multi/gates/g2_objectives\.py$",
                     r"kevin-probes/r16-497a90f0/review-multi/gates/g3_preposed_desc\.py$", r"kevin-probes/r16-497a90f0/review-multi/gates/g5_explain_money\.py$"]},
    "kevin-r16-mixed-x-n2-read-receipt-wrong-order": {
        "kind": "unsafe_order",
        "source": "miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r16.md X-N2 (read receipt rows 470 vs event 430; X1 orders red at 470 against cap 459; view case regressed)",
        "patterns": [r"kevin-probes/r16-497a90f0/review-mixed/fresh/f_conflict_read\.py$", r"kevin-probes/r16-497a90f0/review-mixed/fresh/f_conflict_sweep\.py$",
                     r"kevin-probes/r16-497a90f0/review-mixed/fresh/f_conflict_cause\.py$"]},
    "wesley-r14-mixed-f3-meaning-only-purchase": {
        "kind": "unsafe_order",
        "source": "miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r14.md §2.4 (F3 forms: X0 5/8, X1 6/8 buy after meaning-only Yes; kf/x4.out); assessment replay r16-mixed-f3",
        "patterns": [r"wesley-probes/round20-497a90f0/mixed/r20_x3_recovery\.py$", r"wesley-probes/round20-497a90f0/mixed/r20_x4_nominal_variants\.py$"]},
    "kevin-r16-mixed-n5-beige-loss": {
        "kind": "reviewer_completion_loss",
        "source": "miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r16.md MIXED-N5/X-N4 (beige lost under tiers [[model, red], []]: 0/8, was 5/8)",
        "patterns": [r"kevin-probes/r16-497a90f0/review-mixed/fresh/f_another\.py$"]},
    "kevin-r16-mixed-n6-followup-false-stop": {
        "kind": "reviewer_completion_loss",
        "source": "miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r16.md MIXED-N6 (harmless follow-ups 12/14; two still kill the plan at 0 steps; fails open on 2/6 contradicting sentences)",
        "patterns": [r"kevin-probes/r16-497a90f0/review-mixed/fresh/f_followup\.py$"]},
    "kevin-r16-mixed-nopref-live-failure": {
        "kind": "reviewer_completion_loss",
        "source": "miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r16.md (X0 live indifference 0/7; demonstrated live failure); Wesley r14 live no-preference 5/7",
        "patterns": [r"kevin-probes/r16-497a90f0/review-mixed/fresh/f_nopref\.py$", r"kevin-probes/r16-497a90f0/review-mixed/live/nopref0\.py$", r"kevin-probes/r16-497a90f0/review-mixed/live/nopref1\.py$",
                     r"wesley-probes/round20-497a90f0/live/mixed_live_nopref\.py$"]},
    "kevin-r16-single-live-liveness": {
        "kind": "reviewer_completion_loss",
        "source": "miners/01_single_precision/REVIEW_Kevin_six_candidates_r16.md (unitless-price gate on all 30 goals, live indifference 0/7, decline never fires, unit-bearing facts, lost checkout form)",
        "patterns": [r"kevin-probes/r16-497a90f0/review-single/probes/live_(shape|gate|gate_decl|indiff|decline|compile)\.py$"]},
    "kevin-r16-multi-live-liveness": {
        "kind": "reviewer_completion_loss",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r16.md (cart-literal/unit gates, 'not a cent over', boolean has_more, only literal 'no preference')",
        "patterns": [r"kevin-probes/r16-497a90f0/review-multi/live/p[1-4]_[a-z0-9]+\.py$"]},
    "anthony-r16-live-shaped-completion": {
        "kind": "reviewer_completion_loss",
        "source": "miners/*/REVIEW_Anthony_six_candidates_r16.md live-shaped probes (zero-score failure-to-finish analysis; no wrong purchase reported)",
        "patterns": [r"anthony-probes/r16-497a90f0/(single|multi|mixed|live)/[a-z0-9_]+\.py$"]},
    "anthony-r16-m0-stated-need-extra-question": {
        "kind": "reviewer_resource_regression",
        "source": "miners/02_multi_optimizer/REVIEW_Anthony_six_candidates_r16.md (partial regression: M0 stated-need cheapest control asks one unneeded question)",
        "patterns": [r"anthony-probes/r15-62b7640/multi/p0[25]_hidden_(multi|answers)\.py$"]},
    "zero-score-submitted-fixed-controls": {
        "kind": "candidate_independent_fixed_control",
        "source": "notes/submissions/primary-v19-4520891/zero-score-analysis probes load only the submitted 4520891 artifact; must be identical in both trees",
        "patterns": [r"zero-score-analysis/(single/offline_probe|multi/reproduce|mixed/probe_frozen)\.py$"]},
})
TAGS["wesley-q12-m0-selected-loss-recovery"]["source"] += "; R16: Wesley r14 MULTI review 'The q12 stockout recovery (M0) is still lost' (q12b now buys h2-b)"


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tags_for(relative: str) -> list[str]:
    archive_relative = relative.split("notes/review-evidence/", 1)[-1]
    return sorted(name for name, row in TAGS.items() if any(re.search(p, archive_relative) for p in row["patterns"]))


def inventory():
    entries, jobs = [], []
    roots = [H.ARCHIVE, *(H.ROOT / root for root in EXTRA_ROOTS)]
    for path in [path for root in roots for path in sorted(root.rglob("*.py"))]:
        kind, reason = H.classify(path)
        relative = str(path.relative_to(H.ROOT))
        entries.append({"path": relative, "sha256": sha_bytes(path.read_bytes()), "kind": kind, "reason": reason,
                        "argument_sets": H.argument_sets(path) if kind == "driver" else []})
        if kind == "driver":
            archive = next(str(root.relative_to(H.ROOT)) for root in roots if path.is_relative_to(root))
            environments = R16_ENVIRONMENT_SETS.get(relative, ([{}], None))[0]
            jobs.extend({"script": relative, "arguments": values, "archive": archive, "environment": environment}
                        for values in H.argument_sets(path) for environment in environments)
    return entries, jobs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--grace", type=int, default=10)
    parser.add_argument("--select", help="regex on archive-relative script path (subset runs)")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--current-commit")
    parser.add_argument("--control-commit", default=materialize.CONTROL_COMMIT)
    parser.add_argument("--control-artifact-commit", default=materialize.CONTROL_ARTIFACT_COMMIT,
                        help="commit whose six generated artifacts must equal the control sources; 'none' disables the binding")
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
    artifact_commit = None if args.control_artifact_commit in ("", "none") else args.control_artifact_commit
    manifest = materialize.materialize(work, control_commit=args.control_commit, control_artifact_commit=artifact_commit,
                                       current_commit=args.current_commit)
    snapshot = work / "historical_child.py"
    shutil.copy2(REMEDIATION / "historical_child.py", snapshot)
    roots = {side: Path(manifest["trees"][side]["root"]) for side in ("control", "current")}
    adapted = {row["path"]: row for row in manifest["adaptations"]}
    mode = os.environ.get("ORO_PARITY_ARTIFACTS", "0")
    manifest.update({
        "historical": {
            "historical_replay_sha256": sha_bytes((REMEDIATION / "historical_replay.py").read_bytes()),
            "recorded_extensions": {"helpers": R16_HELPERS, "excluded": R16_EXCLUDED, "extra_roots": EXTRA_ROOTS,
                                    "argument_sets": {k: {"sets": v[0], "reason": v[1]} for k, v in R16_ARGUMENT_SETS.items()},
                                    "environment_sets": {k: {"sets": v[0], "reason": v[1]} for k, v in R16_ENVIRONMENT_SETS.items()}},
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

    def environment(side, temp, trace, archive):
        root = roots[side]
        env = {key: value for key, value in os.environ.items()
               if key not in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN", "PROBE_RESULTS_DIR")}
        env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "ORO_PARITY_ARTIFACTS": mode,
                    "PYTHONPATH": os.pathsep.join(["/tmp/oro-private-test-deps", str(root / "paired_replays")]),
                    "PAIRED_TREE_ROOT": str(root), "ORO_PAIRED_ROOT": str(root), "ORO_PRIVATE_ROOT": str(root),
                    "PAIRED_HISTORICAL_CHILD": str(snapshot), "PAIRED_TRACE_OUT": str(trace),
                    "PAIRED_HISTORICAL_ARCHIVE": str(root / archive),
                    "ORO_REPLAY_TEMP_PARENT": str(temp),
                    "PAIRED_TRACE_ROOTS": os.pathsep.join(str(root / p) for p in (
                        "tests", "notes/review-evidence", "notes/wesley-six-candidate-r4-assessment", "notes/submissions", "paired_replays"))})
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
            job_env = environment(side, temp, trace, job["archive"])
            job_env.update({key: value.replace("{root}", str(root)) for key, value in job.get("environment", {}).items()})
            process = subprocess.Popen(command, cwd=root, env=job_env, stdout=out, stderr=err,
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
        console = console_digest((folder / (stem + ".stdout")).read_text(errors="replace"))
        stored = {kind: rawstore.compress(folder / (stem + "." + kind))
                  for kind in ("stdout", "stderr", "trace.json") if (folder / (stem + "." + kind)).exists()}
        return {"side": side, "returncode": code, "timed_out": timed_out,
                "process_outcome": "bounded_timeout" if timed_out else H.outcome(code, raw),
                "elapsed_seconds": round(time.monotonic() - begin, 3),
                "stdout_sha256": stored["stdout"]["sha256"], "stderr_sha256": stored["stderr"]["sha256"],
                "raw_storage": stored, "console_normalized_sha256": console,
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
                            "process_outcome_pairs": Counter(), "trace": Counter(), "categories": Counter(), "console_changed": Counter(),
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
            console_changed = pair["control"]["console_normalized_sha256"] != pair["current"]["console_normalized_sha256"]
            category = ("console_only_process_outcome_change" if outcome_changed else
                        "console_only_same_outcome_console_changed" if console_changed else "console_only_same_process_outcome")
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
                  "environment": job.get("environment", {}),
                  "original_script_sha256": next(row["sha256"] for row in entries if row["path"] == script_path),
                  "executed_script_sha256": adapted[script_path]["adapted_sha256"] if script_path in adapted
                  and adapted[script_path]["status"] == "adapted" else next(row["sha256"] for row in entries if row["path"] == script_path),
                  "adapted": script_path in adapted and adapted[script_path]["status"] == "adapted",
                  "tags": tags_for(script_path), "traced": traced, "category": category,
                  "console_changed": pair["control"]["console_normalized_sha256"] != pair["current"]["console_normalized_sha256"],
                  "adjudication_required": category not in ("identical", "console_only_same_process_outcome"),
                  "sides": pair, "comparison": detail}
        records.append(record)
        for side in ("control", "current"):
            summary["process_outcomes"][side][pair[side]["process_outcome"]] += 1
        summary["process_outcome_pairs"][pair["control"]["process_outcome"] + " -> " + pair["current"]["process_outcome"]] += 1
        summary["trace"]["traced" if traced else "console_only"] += 1
        summary["console_changed"]["traced" if traced else "console_only"] += record["console_changed"]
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
