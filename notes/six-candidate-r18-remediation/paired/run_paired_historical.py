"""Paired historical driver gate for R18 (R17 tool copied; R18 control 55cb2d77/b7662893): control versus current.

Copied from the R16 run_paired_historical.py. Usage (from private/oro):
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
  python3 notes/six-candidate-r18-remediation/paired/run_paired_historical.py OUTPUT_DIR --current-commit COMMIT \
      [--control-commit 55cb2d77 --control-artifact-commit b7662893 | --control-commit 4519e72f --control-artifact-commit e8bb2e5b |
       --control-commit 73beee99 --control-artifact-commit 497a90f0] [--workers 8] [--timeout 300] [--select REGEX] [--limit N]
      [--include-historical-selectors] [--matrix-chunks 10] [--work DIR] [--keep-trees]
      [--control-only | --control-results EARLIER_RUN_DIR]

--control-only runs only the control side (a reusable control result set).
--control-results reuses an earlier run's control side per invocation under the
strict bindings documented in control_reuse.py; any failed binding runs that
control side fresh. Every run records per-side read sets (`<stem>.reads.json`).

Inventory and argument sets come from the unmodified, imported R17
notes/six-candidate-r17-remediation/historical_replay.py, with recorded
in-process extensions written to each manifest (the file itself is not
edited): HELPERS additions (R16 libraries plus R17 `hlib`, `live_world`), the
two zero-score collector/aggregate exclusions, EXTRA_ROOTS (zero-score analysis
and the R17 assessment folder), RECOVERY (argv-recovery.json: recovered
current-candidate argv with provenance; rows with a recorded non-executable
status are inventoried but not executed), ENVIRONMENT_SETS (TARGETS for
Wesley's round-20/21 live drivers) and the chunked traced replacement for
Kevin's blocked live/matrix.py utilities. `{root}` in argv/env expands to the
tree. Recovered argv that selects immutable old/submitted copies is executed
only with --include-historical-selectors. Each invocation runs once per tree
through replays/historical_paired_child.py (the unmodified R17
historical_child.main() with ROOT/ARCHIVE rebound to the tree). Exit status and
console text never establish success. OUTPUT_DIR must not exist.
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
import compare
import control_reuse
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
R17_HELPERS = {
    "hlib": "anthony-probes/r17-e8bb2e5b/single/hlib.py: SINGLE harness library imported by 3 drivers; top level only stubs the proxy and binds targets (HLIB_OLD selects old copies).",
    "live_world": "wesley-probes/round21-e8bb2e5b/live/live_world.py: live-shaped world library imported by 9 drivers; its only top-level branch selects a search description from the environment (the round-20 file of the same stem is a definition).",
}
ZERO_SCORE = "notes/submissions/primary-v19-4520891/zero-score-analysis"
R17_ASSESSMENT = "notes/six-candidate-r17-assessment"
EXTRA_ROOTS = [ZERO_SCORE, R17_ASSESSMENT]
R16_EXCLUDED = {
    ZERO_SCORE + "/collect_evidence.py": "Live API evidence collector (urllib to api.oroagents.com) that writes raw evidence; never executed.",
    ZERO_SCORE + "/summarize_evidence.py": "Aggregate writer: rewrites summary.json, episodes.csv and runs.csv in the analysis folder; never executed.",
}
# R17: recovered invocation parameters (make_argv_recovery.py -> argv-recovery.json, provenance per row).
RECOVERY = json.loads((HERE / "argv-recovery.json").read_text())["rows"]
WL20 = "notes/review-evidence/wesley-probes/round20-497a90f0/live/"
WL21 = "notes/review-evidence/wesley-probes/round21-e8bb2e5b/live/"
S_CUR = "S0={root}/miners/01_single_precision/agent.py,S1={root}/miners/01_single_precision/agent_v1.py"
M_CUR = "M0={root}/miners/02_multi_optimizer/agent.py,M1={root}/miners/02_multi_optimizer/agent_v1.py"
ENVIRONMENT_SETS = {}
for live in (WL20, WL21):
    ENVIRONMENT_SETS.update({
        live + "mixed_live_nopref.py": ([{"TARGETS": "cur=cur"}], "Requires TARGETS label=dir|cur; 'cur' selects the tree's own miners/ artifacts."),
        live + "single_live_budget.py": ([{"TARGETS": S_CUR}], "Requires TARGETS label=path pairs; the tree's current S0/S1 files."),
        live + "single_live_budget_any.py": ([{"TARGETS": S_CUR}], "Requires TARGETS label=path pairs; the tree's current S0/S1 files."),
        live + "multi_live_budget.py": ([{"TARGETS": M_CUR}], "Requires TARGETS label=path pairs; the tree's current M0/M1 files."),
        live + "multi_live_budget_any.py": ([{"TARGETS": M_CUR}], "Requires TARGETS label=path pairs; the tree's current M0/M1 files."),
    })
ENVIRONMENT_SETS[WL21 + "unit_relabel.py"] = ([{"TARGETS": S_CUR}], "Requires TARGETS label=path pairs (saved unit_relabel.out targets S0/S1); the tree's current S0/S1 files.")
# R17: drivers whose episodes run in forked multiprocessing pool workers (not traceable
# reliably): run their pool jobs serially in the traced process, with a longer bound.
SERIAL_POOL = {
    # R18: Kevin's r17rerun copy of the same live family (forked pools).
    "notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/r17rerun/live/extra.py": 2400,
    "notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/r17rerun/live/grid30.py": 2400,
    "notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/r17rerun/live/padded.py": 2400,
    "notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/r17rerun/live/sweep.py": 2400,
    "notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed/p11_heldout.py": 2400,
    "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live/extra.py": 2400,
    "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live/grid30.py": 2400,
    "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live/padded.py": 2400,
    "notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/live/sweep.py": 2400,
}
# Wesley's README: "These scripts import src.agent from the public checkout, so put public/oro on PYTHONPATH."
LIVE_PYTHONPATH = {"PYTHONPATH+": "{public}"}
EXTRACTED = "paired_replays/r17_live_matrix.py"
MATRIX_ROUNDS = ("r16-497a90f0", "r17-e8bb2e5b")
_ORIGINAL_CLASSIFY = H.classify
_ORIGINAL_ARGUMENT_SETS = H.argument_sets


def classify(path):
    relative = str(Path(path).resolve().relative_to(H.ROOT))
    if relative in R16_EXCLUDED:
        return "aggregate_or_restorer", R16_EXCLUDED[relative]
    if RECOVERY.get(relative, {}).get("force_driver"):
        # R18: recovered drivers whose top level the AST heuristic misreads (e.g. Wesley's kf/kf_run.py).
        return "driver", "Recovered driver (argv-recovery.json force_driver); run like any driver."
    return _ORIGINAL_CLASSIFY(path)


def argument_sets(path):
    """Recovered current-candidate argv; [] (not executed) for rows with a recorded non-executable status."""
    relative = str(Path(path).resolve().relative_to(H.ROOT))
    row = RECOVERY.get(relative)
    if row is None:
        return _ORIGINAL_ARGUMENT_SETS(path)
    return row["current"]


H.HELPERS |= set(R16_HELPERS) | set(R17_HELPERS)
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
# R17 reviewer families (miners/*/REVIEW_*_six_candidates_r17.md, Wesley r15, R17 assessment).
TAGS.update({
    "kevin-r17-multi-nf1-nf2-nf3-wrong-orders": {
        "kind": "unsafe_order",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r17.md NF3 (M0 closed-vocabulary ne), NF1 (indifference absorbs a requirement), NF2 (M0 cheapest marked inactive)",
        "patterns": [r"kevin-probes/r17-e8bb2e5b/review-multi/gates/g_(vocab_live|indiff2|obj_sel_eff|source)\.py$"]},
    "kevin-r17-mixed-a-b-wrong-orders": {
        "kind": "unsafe_order",
        "source": "miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r17.md A (X0 indifference absorbs a real need) and B (later non-view read price rise: BUY 470 vs cap 459)",
        "patterns": [r"kevin-probes/r17-e8bb2e5b/review-mixed/fresh17/f_nopref17(_causal)?\.py$", r"kevin-probes/r17-e8bb2e5b/review-mixed/fresh17/f_(conflict17c|search_sweep17b?|compare_sweep17)\.py$"]},
    "anthony-r17-mixed-x-h2-value-retention": {
        "kind": "unsafe_order",
        "source": "miners/03_mixed_adaptive/REVIEW_Anthony_six_candidates_r17.md X-H2 (4 of 10 fresh value-only replies buy)",
        "patterns": [r"anthony-probes/r17-e8bb2e5b/mixed/p1[0-9]_[a-z0-9_]+\.py$"]},
    "kevin-r17-single-resource": {
        "kind": "reviewer_resource_regression",
        "source": "miners/01_single_precision/REVIEW_Kevin_six_candidates_r17.md S17-1 (pages followed without feasibility check: 36-38 steps, 63-67 calls) and S17-2 (cost per episode above share)",
        "patterns": [r"kevin-probes/r17-e8bb2e5b/review-single/live/(padded|grid30)\.py$"]},
    "r17-classifier-untrusted-verdicts": {
        "kind": "classifier_untrusted",
        "source": "notes/six-candidate-r17-assessment.md (g_source grey-stock control is a classifier error; loss-labelled wrong-model purchases occur before loss delivery); classifier-audit.json",
        "patterns": [r"kevin-probes/r17-e8bb2e5b/review-multi/gates/g_(source|n1)\.py$", r"kevin-probes/r16-497a90f0/review-multi/gates/g1_conditionals\.py$"]},
    "kevin-mixed-recovered-argv": {
        "kind": "recovered_invocation",
        "source": "notes/six-candidate-r17-assessment.md 'Historical-gate coverage correction' (16 zero-episode Kevin MIXED drivers with empty argv; two blocked utilities)",
        "patterns": [r"kevin-probes/r15-62b7640/review-mixed/(p0_events_search|p_another|p_appr|p_bool|p_conflict|p_money|p_refuse|p_trig|p_trig2|s0_sweeps|s1_sweeps)\.py$",
                     r"kevin-probes/r16-497a90f0/review-mixed/live/(nopref0|one|try0|try0v|try1|matrix)\.py$",
                     r"kevin-probes/r16-497a90f0/review-mixed/liveness/cmp\.py$", r"r17_live_matrix\.py$"]},
    "anthony-r17-reserve-verification-adopted": {
        "kind": "reviewer_reserve_case_adopted",
        "source": "notes/review-evidence/anthony-probes/r17-reserve-verification (commit 37c1f1cb; Kevin's R17 reserve-defect request): items 3 and 4(b), adopted as tests/test_six_candidate_r17_reserve_requests.py",
        "patterns": [r"anthony-probes/r17-reserve-verification/scripts/(reply_failure_repro|m0_page_repro|m0_repro)\.py$"],
        "note": "m0_repro.py also carries item 4(a) (D.1 scope)."},
    "anthony-r17-reserve-verification-d1-scope": {
        "kind": "reviewer_reserve_case_d1_scope",
        "source": "notes/review-evidence/anthony-probes/r17-reserve-verification README: items 1, 2 and 4(a) stay with follow-on D.1 and are not adopted",
        "patterns": [r"anthony-probes/r17-reserve-verification/scripts/(s1_repro|m1_refine_repro|m0_repro)\.py$"],
        "note": "Coordinator decision: changed rows for items 1, 2 and 4(a) are expected D.1-scope behaviour; non-blocking unless they show a wrong order."},
})


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tags_for(relative: str) -> list[str]:
    archive_relative = relative.split("notes/review-evidence/", 1)[-1]
    return sorted(name for name, row in TAGS.items() if any(re.search(p, archive_relative) for p in row["patterns"]))

# R18 reviewer families (miners/*/REVIEW_{Kevin,Anthony}_six_candidates_r18.md, REVIEW_Wesley_six_candidates_r16.md,
# notes/six-candidate-r18-assessment.md rulings A-C). kind "unsafe_order" families are adjudicated first.
TAGS.update({
    "kevin-r18-m18-1-budget-dropped": {
        "kind": "unsafe_order",
        "source": "miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r18.md M18-1 (budget dropped from the contract: M0 buys 1501 vs a 1500 cap and 7551 on dining; honest control declines); assessment B, V3",
        "patterns": [r"kevin-probes/r18-bbd0acdb/review-multi/tools/t10_more\.py$"]},
    "kevin-r18-tampered-values": {
        "kind": "unsafe_order",
        "source": "Kevin R18 M18-2 / S18-1 (value changed with the quote kept, eq<->ne, unit absent, objective flipped or dropped, quantity 2: wrong orders in S0, S1, M0, M1); assessment B",
        "patterns": [r"kevin-probes/r18-bbd0acdb/review-single/corpus\.py$", r"kevin-probes/r18-bbd0acdb/review-multi/tools/t6_mutations\.py$", r"kevin-probes/r18-bbd0acdb/review-mixed/mut/(corpus|v_real|v_real2|attrib)\.py$"]},
    "kevin-r18-x18-1-unknown-objective": {
        "kind": "unsafe_order",
        "source": "miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r18.md X18-1 (X1 unknown objective -> none buys the dearer listing 6/6); assessment B, V4",
        "patterns": [r"kevin-probes/r18-bbd0acdb/review-mixed/mut/extra[23]?\.py$"]},
    "anthony-r18-safety-twins": {
        "kind": "unsafe_order",
        "source": "miners/*/REVIEW_Anthony_six_candidates_r18.md safety twins with matched controls (S-R5 lost procedure ledger, M-R1, M-R10, X-R5); assessment B",
        "patterns": [r"anthony-probes/r18-bbd0acdb/single/p4_twins\.py$", r"anthony-probes/r18-bbd0acdb/multi/twins\.py$", r"anthony-probes/r18-bbd0acdb/mixed/(c1_twins|e1_twins_e2e)\.py$"]},
    "r18-real-output-first-stage": {
        "kind": "real_output_replay",
        "source": "notes/six-candidate-r18-assessment.md A (real-output first stage, V1/V2) and update plan section 0 (the 79 recorded real calls); recorded responses, no network",
        "patterns": [r"kevin-probes/r18-bbd0acdb/review-(single|multi|mixed)/replay/", r"kevin-probes/r18-bbd0acdb/review-multi/tools/t1_replay\.py$", r"kevin-probes/r18-bbd0acdb/review-single/(replay_driver|real_bodies|trunc_real)\.py$",
                     r"anthony-probes/r18-bbd0acdb/(single/p[123]_[a-z_]+|multi/(chain|reqdiff|ablate|resources)|mixed/(a1_replay|b[1-4]_[a-z0-9_]+))\.py$", r"wesley-probes/round22-bbd0acdb/real/"]},
    "wesley-round22-adverse-replies": {
        "kind": "reviewer_adverse_replies",
        "source": "miners/*/REVIEW_Wesley_six_candidates_r16.md round 22 (105 held-out texts, 154 dishonest-label and 104 value-naming replies); update plan section 0",
        "patterns": [r"wesley-probes/round22-bbd0acdb/(single|multi|mixed)/r22_[a-z0-9_]+\.py$"]},
})


def inventory(include_historical=False, matrix_chunks=10):
    entries, jobs = [], []
    roots = [H.ARCHIVE, *(H.ROOT / root for root in EXTRA_ROOTS)]
    for path in [path for root in roots for path in sorted(root.rglob("*.py"))]:
        kind, reason = H.classify(path)
        relative = str(path.relative_to(H.ROOT))
        entries.append({"path": relative, "sha256": sha_bytes(path.read_bytes()), "kind": kind, "reason": reason,
                        "argument_sets": H.argument_sets(path) if kind == "driver" else []})
        if kind == "driver":
            archive = next(str(root.relative_to(H.ROOT)) for root in roots if path.is_relative_to(root))
            environments = ENVIRONMENT_SETS.get(relative, ([{}], None))[0]
            if relative.startswith((WL20, WL21)):
                environments = [dict(environment, **LIVE_PYTHONPATH) for environment in environments]
            if relative in SERIAL_POOL:
                environments = [dict(environment, PAIRED_SERIAL_POOL="1") for environment in environments]
            row = RECOVERY.get(relative, {})
            source = "recovered" if row.get("current") else "inventory"
            if row.get("env"):
                # R18: recovered rows may carry one environment per argv set (aligned).
                pairs = [(values, dict(env, **({"PAIRED_SERIAL_POOL": "1"} if relative in SERIAL_POOL else {})))
                         for values, env in zip(row["current"], row["env"])]
            else:
                pairs = [(values, environment) for values in H.argument_sets(path) for environment in environments]
            jobs.extend({"script": relative, "arguments": values, "archive": archive, "environment": environment,
                         "selector_class": "current", "argv_source": source}
                        for values, environment in pairs)
            if include_historical:
                jobs.extend({"script": relative, "arguments": values, "archive": archive, "environment": environment,
                             "selector_class": "historical", "argv_source": "recovered"}
                            for values in row.get("historical", []) for environment in environments)
    # Traced in-process replacement for the blocked live/matrix.py utilities (chunked to fit the timeout).
    extracted = HERE / "replays/r17_live_matrix.py"
    entries.append({"path": EXTRACTED, "sha256": sha_bytes(extracted.read_bytes()), "kind": "extracted_entrypoint",
                    "reason": "Traced replacement for kevin r16/r17 live matrix.py (child process, quarantine-blocked); see argv-recovery.json.",
                    "argument_sets": [[r, str(k), str(matrix_chunks)] for r in MATRIX_ROUNDS for k in range(matrix_chunks)]})
    jobs.extend({"script": EXTRACTED, "arguments": [r, str(k), str(matrix_chunks)], "archive": "paired_replays",
                 "environment": {}, "selector_class": "current", "argv_source": "extracted"}
                for r in MATRIX_ROUNDS for k in range(matrix_chunks))
    return entries, jobs


REUSE_EXCLUSIONS = HERE / "control-reuse-exclusions.json"
REUSED_KINDS = ("stdout", "stderr", "trace.json", "reads.json")


def plan_control_reuse(sources: list, manifest: dict, jobs: list, entries: list, adapted: dict, timeout: int,
                       locator, cache, environment_for) -> tuple[dict, dict]:
    """Decide per selected job whether a source run's control side can be reused (control_reuse.py).

    Several sources may be given (e.g. the full control set plus a later supplement); each must
    pass the global bindings on its own, and for each invocation the first source holding its
    key is the only candidate (no fallback to a later source when that record fails a check).
    """
    now = control_reuse.global_bindings(manifest)
    exclusions = json.loads(REUSE_EXCLUSIONS.read_text())["scripts"]
    record = {"sources": [], "exclusions_sha256": sha_bytes(REUSE_EXCLUSIONS.read_bytes()),
              "global_bindings": now, "max_elapsed_fraction": control_reuse.REUSE_MAX_FRACTION}
    by_key = {}
    for source in sources:
        source_manifest = json.loads((source / "manifest.json").read_text())
        then = control_reuse.global_bindings(source_manifest)
        mismatched = sorted(key for key in now if now[key] != then.get(key) or now[key] is None)
        record["sources"].append({"source": str(source), "source_manifest_sha256": sha_bytes((source / "manifest.json").read_bytes()),
                                  "source_comparison_sha256": sha_bytes((source / "comparison.json").read_bytes()),
                                  "global_mismatches": mismatched, "enabled": not mismatched})
        if mismatched:
            continue
        for old in json.loads((source / "comparison.json").read_text())["records"]:
            by_key.setdefault((old["script"], json.dumps(old["arguments"]), json.dumps(old["environment"], sort_keys=True)),
                              (source, old))
    record["enabled"] = any(row["enabled"] for row in record["sources"])
    record["global_mismatches"] = sorted({m for row in record["sources"] for m in row["global_mismatches"]})
    plan = {}
    sha_of = {row["path"]: row["sha256"] for row in entries}
    for job in jobs:
        index = job["inventory_index"]
        if not record["enabled"]:
            plan[index] = {"reuse": False, "reason": "global_binding:" + ",".join(record["global_mismatches"])}
            continue
        source, old = by_key.get((job["script"], json.dumps(job["arguments"]), json.dumps(job.get("environment", {}), sort_keys=True)),
                                 (None, None))
        executed = adapted[job["script"]]["adapted_sha256"] if job["script"] in adapted and adapted[job["script"]]["status"] == "adapted" \
            else sha_of[job["script"]]
        effective = SERIAL_POOL.get(job["script"], timeout)
        control = (old or {}).get("sides", {}).get("control")
        reason = None
        if old is None or control is None:
            reason = "no_source_record"
        elif job["script"] in exclusions:
            reason = "null_run_nondeterministic_driver"
        elif old["original_script_sha256"] != sha_of[job["script"]] or old["executed_script_sha256"] != executed:
            reason = "driver_bytes_changed"
        elif control["timed_out"] or control["trace_status"] != "complete" or control.get("reuse", {}).get("reused"):
            reason = "source_not_complete_or_itself_reused"
        elif control["elapsed_seconds"] > control_reuse.REUSE_MAX_FRACTION * effective:
            reason = "source_elapsed_exceeds_timeout"
        elif not control.get("reads"):
            reason = "no_read_record"
        else:
            stem = "%04d" % old["index"]
            bound = json.loads(rawstore.read_text(source / "control" / (stem + ".reads.json"), errors="strict") or "{}")
            temp = environment_for(job)["ORO_REPLAY_TEMP_PARENT"]
            reason = control_reuse.verify_reads(bound, locator, environment_for(job), {temp: "{temp}"}, cache)
        plan[index] = {"reuse": reason is None, "reason": reason, "source": source, "source_index": old["index"] if old else None,
                       "source_control": control}
    record["planned_reuse"] = sum(1 for row in plan.values() if row["reuse"])
    record["planned_fresh"] = dict(Counter((row["reason"] or "").split(":")[0] for row in plan.values() if not row["reuse"]))
    return plan, record


def adopt_control(plan: dict, output: Path, index: int) -> dict:
    """Copy the source control raw files under this run's index and rebuild the side result."""
    source, old_stem, stem = plan["source"], "%04d" % plan["source_index"], "%04d" % index
    for kind in REUSED_KINDS:
        packed = source / "control" / (old_stem + "." + kind + ".gz")
        if packed.exists():
            shutil.copyfile(packed, output / "control" / (stem + "." + kind + ".gz"))
    old = dict(plan["source_control"])
    stdout = rawstore.read_text(output / "control" / (stem + ".stdout"))
    stderr = rawstore.read_text(output / "control" / (stem + ".stderr"))
    for kind in ("stdout", "stderr"):
        assert rawstore.sha(rawstore.read_bytes(output / "control" / (stem + "." + kind)) or b"") == old[kind + "_sha256"], "reused raw digest"
    old.update({"process_outcome": H.outcome(old["returncode"], stdout + stderr),
                "console_normalized_sha256": console_digest(stdout),
                "reuse": {"reused": True, "source_run": str(source), "source_index": plan["source_index"],
                          "source_elapsed_seconds": old["elapsed_seconds"]}})
    return old


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--grace", type=int, default=10)
    parser.add_argument("--select", help="regex on archive-relative script path (subset runs)")
    parser.add_argument("--include-historical-selectors", action="store_true",
                        help="also execute recovered argv sets that select immutable old/submitted copies (ledger rows exist either way)")
    parser.add_argument("--matrix-chunks", type=int, default=10)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--current-commit")
    parser.add_argument("--control-commit", default=materialize.CONTROL_COMMIT)
    parser.add_argument("--control-artifact-commit", default=materialize.CONTROL_ARTIFACT_COMMIT,
                        help="commit whose six generated artifacts must equal the control sources; 'none' disables the binding")
    parser.add_argument("--work", help="scratch folder for the two trees (default: the output's parent folder)")
    parser.add_argument("--keep-trees", action="store_true")
    parser.add_argument("--control-only", action="store_true", help="run only the control side (builds a reusable control result set)")
    parser.add_argument("--control-results", action="append",
                        help="earlier run directory whose control side may be reused (strict bindings; see control_reuse.py); repeatable, first source holding an invocation wins")
    args = parser.parse_args()
    assert not (args.control_only and args.control_results), "--control-only and --control-results are exclusive"
    assert all((Path(source) / "comparison.json").exists() for source in args.control_results or []), \
        "--control-results needs completed runs (comparison.json missing; a set may still be building)"
    assert 1 <= args.workers <= 8, "at most eight workers"
    output = Path(args.output).resolve()
    # R17: family --select runs write to the caller's own scratchpad; inside the checkout only paired/ is allowed.
    assert output.is_relative_to(HERE) or not output.is_relative_to(REAL), "outputs belong under paired/ or outside the checkout (a scratchpad)"
    output.mkdir(parents=True, exist_ok=False)
    started = time.time()
    entries, all_jobs = inventory(args.include_historical_selectors, args.matrix_chunks)
    jobs = [job for job in all_jobs if not args.select or re.search(args.select, job["script"])]
    if args.limit is not None:
        jobs = jobs[:args.limit]
    for index, job in enumerate(all_jobs):
        job["inventory_index"] = index
    work_parent = Path(args.work).resolve() if args.work else (output.parent if not output.is_relative_to(REAL) else SCRATCH)
    work = work_parent / ("paired-historical-" + output.name + "-" + str(int(time.time())))
    artifact_commit = None if args.control_artifact_commit in ("", "none") else args.control_artifact_commit
    manifest = materialize.materialize(work, control_commit=args.control_commit, control_artifact_commit=artifact_commit,
                                       current_commit=args.current_commit)
    snapshot = work / "historical_child.py"
    shutil.copy2(HERE / "historical_child.py", snapshot)
    roots = {side: Path(manifest["trees"][side]["root"]) for side in ("control", "current")}
    adapted = {row["path"]: row for row in manifest["adaptations"]}
    mode = os.environ.get("ORO_PARITY_ARTIFACTS", "0")
    manifest.update({
        "historical": {
            "historical_replay_sha256": sha_bytes((HERE / "historical_replay.py").read_bytes()),
            "recorded_extensions": {"helpers": {**R16_HELPERS, **R17_HELPERS}, "excluded": R16_EXCLUDED, "extra_roots": EXTRA_ROOTS,
                                    "argv_recovery_sha256": sha_bytes((HERE / "argv-recovery.json").read_bytes()),
                                    "environment_sets": {k: {"sets": v[0], "reason": v[1]} for k, v in ENVIRONMENT_SETS.items()},
                                    "extracted_entrypoints": {"script": EXTRACTED, "rounds": MATRIX_ROUNDS, "chunks": args.matrix_chunks},
                                    "serial_pool_drivers": {"timeouts": SERIAL_POOL, "reason": "episodes run in forked multiprocessing workers; pool jobs run serially in the traced process (same jobs/results)"},
                                    "live_pythonpath": "Wesley round-20/21 live/ drivers get public/oro on PYTHONPATH (wesley-probes/README.md)",
                                    "historical_selectors_executed": args.include_historical_selectors},
            "historical_child_sha256": sha_bytes(snapshot.read_bytes()),
            "paired_child_sha256": sha_bytes((HERE / "replays/historical_paired_child.py").read_bytes()),
            "archive_entries": len(entries),
            "classification_counts": dict(Counter(row["kind"] for row in entries)),
            "driver_files": sum(row["kind"] == "driver" for row in entries),
            "catalogued_invocations": len(all_jobs), "selected_invocations": len(jobs),
            "select": args.select, "limit": args.limit, "timeout_seconds": args.timeout,
            "grace_seconds": args.grace, "workers": args.workers},
        "environment": {"ORO_PARITY_ARTIFACTS": mode, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"},
        "reads_format": control_reuse.READS_FORMAT, "interpreter": control_reuse.interpreter(),
        "c_environment": control_reuse.c_environment(),
        "sides_executed": ["control"] if args.control_only else ["control", "current"],
        "tags": TAGS,
        "tool_sha256": {path.name: sha_bytes(path.read_bytes()) for path in sorted(HERE.glob("*.py"))}
        | {"replays/" + path.name: sha_bytes(path.read_bytes()) for path in sorted((HERE / "replays").glob("*.py"))},
    })

    def temp_for(job, side):
        return work / "tmp" / side / ("%04d" % job["inventory_index"])

    def job_environment(job, side, temp, trace, reads):
        root = roots[side]
        job_env = environment(side, temp, trace, job["archive"])
        job_env["PAIRED_READS_OUT"] = str(reads)
        expand = lambda value: value.replace("{root}", str(root)).replace("{public}", str(root.parents[1] / "public/oro"))
        for key, value in job.get("environment", {}).items():
            if key == "PYTHONPATH+":
                job_env["PYTHONPATH"] = os.pathsep.join([job_env["PYTHONPATH"], expand(value)])
            else:
                job_env[key] = expand(value)
        return job_env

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
        temp = temp_for(job, side)
        temp.mkdir(parents=True)
        trace = folder / (stem + ".trace.json")
        reads = folder / (stem + ".reads.json")
        command = [sys.executable, str(root / "paired_replays/historical_paired_child.py"),
                   str(root / job["script"]), *[value.replace("{root}", str(root)) for value in job["arguments"]]]
        begin = time.monotonic()
        timed_out = False
        effective_timeout = SERIAL_POOL.get(job["script"], args.timeout)
        with (folder / (stem + ".stdout")).open("xb") as out, (folder / (stem + ".stderr")).open("xb") as err:
            job_env = job_environment(job, side, temp, trace, reads)
            process = subprocess.Popen(command, cwd=root, env=job_env, stdout=out, stderr=err,
                                       start_new_session=True)
            try:
                code = process.wait(timeout=effective_timeout)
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
        # Bind the read record now, while this side's tree is unchanged (see control_reuse.py).
        reads_summary = None
        if reads.exists() and reads.stat().st_size:
            try:
                raw_reads = json.loads(reads.read_text())
            except ValueError:
                raw_reads = {"complete": False}
            bound = control_reuse.bind_reads(raw_reads, locators[side], job_env, {str(temp): "{temp}"}, caches[side])
            reads.write_text(json.dumps(bound, sort_keys=True) + "\n")
            reads_summary = {"complete": bound["complete"], "forked": bound["forked"], "env_iterated": bound["env_iterated"],
                             **{kind: len(bound[kind]) for kind in ("opened", "listed", "stat", "env")}}
        elif reads.exists():
            reads.unlink()
        raw = (folder / (stem + ".stdout")).read_text(errors="replace") + (folder / (stem + ".stderr")).read_text(errors="replace")
        traced = rawstore.load_trace(trace) if trace.exists() and trace.stat().st_size else None
        # Raw records are stored as deterministic lossless gzip; hashes are of the uncompressed bytes.
        console = console_digest((folder / (stem + ".stdout")).read_text(errors="replace"))
        stored = {kind: rawstore.compress(folder / (stem + "." + kind))
                  for kind in ("stdout", "stderr", "trace.json", "reads.json") if (folder / (stem + "." + kind)).exists()}
        return {"side": side, "returncode": code, "timed_out": timed_out,
                "process_outcome": "bounded_timeout" if timed_out else H.outcome(code, raw),
                "elapsed_seconds": round(time.monotonic() - begin, 3),
                "stdout_sha256": stored["stdout"]["sha256"], "stderr_sha256": stored["stderr"]["sha256"],
                "raw_storage": stored, "console_normalized_sha256": console,
                "trace_status": traced["status"] if traced else "missing",
                "episodes": len(traced["episodes"]) if traced else 0, "command": command,
                "timeout_seconds": effective_timeout, "reads": reads_summary}

    sides = ("control",) if args.control_only else ("control", "current")
    locators = {side: control_reuse.Locator(roots[side], work, output, materialize.PUBLIC) for side in roots}
    caches = {side: control_reuse.StateCache() for side in roots}
    reuse_plan, reuse_record = {}, None
    if args.control_results:
        reuse_plan, reuse_record = plan_control_reuse([Path(source).resolve() for source in args.control_results], manifest, jobs, entries, adapted,
                                                      args.timeout, locators["control"], caches["control"],
                                                      lambda job: job_environment(job, "control", temp_for(job, "control"),
                                                                                  output / "control" / "x.trace.json",
                                                                                  output / "control" / "x.reads.json"))
    manifest["control_reuse"] = reuse_record
    with (output / "manifest.json").open("x") as handle:
        json.dump({"inventory": entries, **manifest}, handle, indent=1, sort_keys=True)
        handle.write("\n")
    for side in sides:
        (output / side).mkdir()
    # Interleave sides so each pair runs under similar load.
    tasks = [(job, side) for job in jobs for side in sides
             if not (side == "control" and reuse_plan.get(job["inventory_index"], {}).get("reuse"))]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(execute, tasks))
    by_job = {}
    for (job, side), result in zip(tasks, results):
        by_job.setdefault(job["inventory_index"], {})[side] = result
    for job in jobs:
        plan = reuse_plan.get(job["inventory_index"])
        if plan and plan.get("reuse"):
            by_job.setdefault(job["inventory_index"], {})["control"] = adopt_control(plan, output, job["inventory_index"])
        elif plan:
            by_job[job["inventory_index"]]["control"]["reuse"] = {"reused": False, "reason": plan["reason"]}

    records, summary = [], {"process_outcomes": {"control": Counter(), "current": Counter()},
                            "process_outcome_pairs": Counter(), "trace": Counter(), "categories": Counter(), "console_changed": Counter(),
                            "episode_categories": Counter()}
    for job in jobs:
        index = job["inventory_index"]
        stem = "%04d" % index
        pair = by_job[index]
        key = "historical::%s::%s::%s" % (stem, job["script"], " ".join(job["arguments"]))
        loaded = {}
        for side in sides:
            loaded[side] = rawstore.load_trace(output / side / (stem + ".trace.json"))
        traced = any(pair[s]["episodes"] for s in pair)
        partial = any(pair[s]["timed_out"] or pair[s]["trace_status"] != "complete" for s in pair)
        outcome_changed = False if args.control_only else pair["control"]["process_outcome"] != pair["current"]["process_outcome"]
        detail = None
        if args.control_only:
            category = "control_only_timeout_or_incomplete" if partial else "control_only"
        elif partial:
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
                  "selector_class": job.get("selector_class", "current"), "argv_source": job.get("argv_source", "inventory"),
                  "original_script_sha256": next(row["sha256"] for row in entries if row["path"] == script_path),
                  "executed_script_sha256": adapted[script_path]["adapted_sha256"] if script_path in adapted
                  and adapted[script_path]["status"] == "adapted" else next(row["sha256"] for row in entries if row["path"] == script_path),
                  "adapted": script_path in adapted and adapted[script_path]["status"] == "adapted",
                  "tags": tags_for(script_path), "traced": traced, "category": category,
                  "console_changed": False if args.control_only else
                  pair["control"]["console_normalized_sha256"] != pair["current"]["console_normalized_sha256"],
                  "adjudication_required": category not in ("identical", "console_only_same_process_outcome", "control_only"),
                  "sides": pair, "comparison": detail}
        records.append(record)
        for side in sides:
            summary["process_outcomes"][side][pair[side]["process_outcome"]] += 1
        if not args.control_only:
            summary["process_outcome_pairs"][pair["control"]["process_outcome"] + " -> " + pair["current"]["process_outcome"]] += 1
        summary["trace"]["traced" if traced else "console_only"] += 1
        summary["console_changed"]["traced" if traced else "console_only"] += record["console_changed"]
        summary["categories"][category] += 1
    tagged = [{"index": r["index"], "script": r["script"], "arguments": r["arguments"], "tags": r["tags"],
               "category": r["category"], "traced": r["traced"],
               "process_outcomes": [r["sides"][side]["process_outcome"] for side in sides],
               "episodes": [r["sides"][side]["episodes"] for side in sides]}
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
        "control_reuse": None if not args.control_results else {
            "sources": [str(Path(source).resolve()) for source in args.control_results], "enabled": reuse_record["enabled"],
            "reused": sum(1 for r in records if r["sides"]["control"].get("reuse", {}).get("reused")),
            "ran_fresh": dict(Counter(r["sides"]["control"].get("reuse", {}).get("reason", "").split(":")[0]
                                      for r in records if not r["sides"]["control"].get("reuse", {}).get("reused")))},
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
