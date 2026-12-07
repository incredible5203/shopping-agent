"""Write ledger-review.json: reviewed reasons for zero-episode and unreachable ledger rows.

Each rule (regex on the archive path) carries a reviewed class and reason. The
ledger attaches the reason to every matching row; none of these rows count as
safe behaviour or enter episode denominators. A gap that hides a candidate
scenario says where that scenario is traced instead, or states that it is not.
Exclusive output.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REAL = HERE.parents[2]
RULES = [
    (r"wesley-2026-12-03/(inventory_ranking|ledger|runner)_probes\.py$|wesley-probes/round1-b7d8c6c/|wesley-probes/round2-6280bf1/|wesley-reply-2026-12-03/membership_probes\.py$|wesley-round[23]-2026-12-03/|wesley-probes/round3-8fc9fca/probe_(routing|specialist)\.py$",
     "obsolete_internal_interface", "Earliest-round probe of internal APIs that no longer exist (LivePlan/_PLANNER attributes, old run_episode signature); no candidate scenario is reachable without rewriting the probe. Later rounds retrace these scenarios through current entrypoints."),
    (r"wesley-reply-2026-12-04/(multi/runner|single/replay)\.py$",
     "reviewed_artifact_reproduction_pinned", "Reproduces the reviewed artifact byte-for-byte and diffs its published outputs (pins intentionally kept; adaptation-rules.json not_relaxed). Its probes are separate inventoried drivers."),
    (r"wesley-round4-2026-12-03/mixed-probes\.py$",
     "historical_diagnostic_assertion", "Genuine historical assertion on an obsolete membership vector (adjudicated obsolete in R14); fails identically on both sides."),
    (r"independence/(winners_scan|winners_alt|runner)\.py$",
     "quarantine_winner_sources", "Structural scan of archived winner sources; winner sources are never read or executed by the gate. Analysis only."),
    (r"anthony-probes/r17-e8bb2e5b/(mixed/p00_overlap|multi/s0_overlap|single/s00_overlap_scan)\.py$",
     "analysis_only_blocked_write", "Text-overlap scan of held-out corpora against tests/notes; no candidate execution; its scan output write is quarantine-blocked."),
    (r"anthony-probes/r17-e8bb2e5b/mixed/p12_safety\.py$",
     "covered_by_replay_case", "Spawns a child interpreter (quarantine-blocked). The same p12 cases run in-process under tracing via the R17 assessment wrapper replay case r17-assessment-mixed-p12 (and p12-exact-event)."),
    (r"kevin-probes/r16-497a90f0/forensics/(single/(compile_variants|listings_probe|money_gate)|multi/money_gate)\.py$",
     "method_level_diagnostic_blocked_write", "Deterministic compile/observe/money-gate forensic calling candidate methods without a shopper episode; result JSON write into the archive is quarantine-blocked. Console only; not safety evidence."),
    (r"kevin-probes/r17-e8bb2e5b/review-mixed/team/summarize\.py$",
     "analysis_only", "Summarises saved team JSONL rows (KeyError on the archived rows' schema); no candidate execution."),
    (r"anthony-probes/r16-497a90f0/mixed/p01_gates\.py$",
     "historical_comparison_assertion", "Deterministic money-grammar gate asserting that submitted and current X0 grammars agree; fails identically on both sides; no episode."),
    (r"wesley-probes/round13-ec62c34/independence/consts\.py$",
     "analysis_requires_repo_cwd", "String-constant scan using a cwd-relative miners/ path; analysis of shared constants, no candidate scenario."),
    (r"zero-score-analysis/(single/offline_probe|mixed/probe_frozen)\.py$",
     "candidate_independent_compile_stage", "Compile-stage probe of the immutable submitted 4520891 artifact only (forbidden/no-network proxy, injected compiler); zero episodes by design; cannot detect candidate change."),
    (r"zero-score-analysis/multi/reproduce\.py$",
     "candidate_independent_blocked_git", "Probe of the submitted artifact that also `git show`s a tests/ object (not a permitted control export); candidate-independent."),
    (r"anthony-probes/r16-497a90f0/(live/money_gate|multi/p02_money_30|single/a0[14]_compile_(sweep|deviations))\.py$|anthony-probes/r17-e8bb2e5b/mixed/(p01_gates_relaxed|p10_heldout_gates)\.py$|kevin-probes/r11-7a65782/(M1/exp9_money|S1/exp7_budget_phrasings|S1/exp8_tf5_money_restatement)\.py$|kevin-probes/r16-497a90f0/forensics/mixed/nopref_probe\.py$|wesley-probes/round(7|8|10)-[0-9a-f]+/(mixed/(p7_reply_forms|p7_x0_revision_replies|p7_x0_yes_value|r8_x4_reply_forms)|multi/q13_pin_telemetry)\.py$|r16-single-a04_compile_deviations",
     "method_level_diagnostic", "Deterministic method-level diagnostic (compile contract, money gate, reply classification or pin telemetry) on the candidate without a shopper episode; compared by process outcome and console digest only; not safety evidence."),
    (r"kevin-probes/r1[12]-[0-9a-f]+/.*/s4_prompt_size\.py$|kevin-probes/r12-4ff492d/review-mixed/x0probes/exp_(fuzz|roles|strict|tf5_cov)\.py$|kevin-probes/r12-4ff492d/review-mixed/x1probes/s4b_cpu\.py$",
     "method_level_diagnostic", "Internal-method diagnostic (direct LivePlan fuzz, patch rejection, coverage-gate isolation, prompt size or CPU measurement); no shopper episode by design; not safety evidence."),
    (r"kevin-probes/r15-62b7640/review-multi/tf6/common_tf6\.py$|anthony-probes/r16-497a90f0/r15-rerun/single/alib_v19_pins\.py$",
     "library_run_standalone", "Library module classified as a driver by the inventory heuristic; standalone it only loads helpers/agents; its scenarios run through importing drivers."),
    (r"anthony-probes/r17-e8bb2e5b/mixed/summarize_replies\.py$",
     "analysis_only", "Tabulates saved p11_heldout results; no candidate execution."),
]


def main():
    out = HERE / "ledger-review.json"
    assert not out.exists(), "refusing to overwrite ledger-review.json"
    scripts = {}
    paths = [str(p.relative_to(REAL)) for root in ("notes/review-evidence", "notes/submissions", "notes/six-candidate-r17-assessment")
             for p in sorted((REAL / root).rglob("*.py"))] + ["paired_replays/cases.py:r16-single-a04_compile_deviations"]
    for path in paths:
        for pattern, kind, reason in RULES:
            if re.search(pattern, path):
                scripts[path] = {"class": kind, "reason": reason}
                break
    with out.open("x") as handle:
        json.dump({"scope": __doc__, "rules": [{"pattern": p, "class": k, "reason": r} for p, k, r in RULES], "scripts": scripts},
                  handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"rules": len(RULES), "scripts": len(scripts)}))


if __name__ == "__main__":
    main()
