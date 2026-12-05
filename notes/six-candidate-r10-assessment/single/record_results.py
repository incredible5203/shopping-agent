"""Summarize only this read-only assessment's actual and published evidence."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROUND16 = "notes/review-evidence/wesley-probes/round16-9130718"
paths = ["AGENTS.md", "implementations/single_precision/agent.py", "implementations/single_precision/alternate.py", "miners/01_single_precision/agent.py", "miners/01_single_precision/agent_v1.py", "miners/01_single_precision/REVIEW_Wesley_six_candidates_r10.md", "miners/01_single_precision/REVIEW_Wesley_six_candidates_r9.md", "notes/wesley-six-candidate-r9-feedback-reply.md", "notes/wesley-six-candidate-r9-feedback.md", "notes/wesley-six-candidate-r9-assessment.md", "winners/raw/suite-160-problems.json", "notes/review-evidence/wesley-probes/round4-1211214/single/harness.py", ROUND16+"/heldout16.py", "notes/review-evidence/wesley-probes/round15-5ae4be8/single/r15_s2_heldout_budget.py", "notes/review-evidence/wesley-probes/round15-5ae4be8/single/r15_s2_heldout_budget.out", ROUND16+"/rerun-round15/single/r15_s2_heldout_budget.out"]
paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/ROUND16/"single").glob("*.py"))]
rows = []
for path in paths:
    raw = (ROOT/path).read_bytes()
    original = subprocess.check_output(["git", "show", "22dbd13:"+path], cwd=ROOT)
    assert raw == original, path
    rows.append({"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "matches_review_commit": True})
subprocess.run(["git", "diff", "--exit-code", "HEAD", "--"], cwd=ROOT, check=True, stdout=subprocess.PIPE)


def money(path):
    counts = {key: {"rows": 0, "expected_outcome_agreement": 0, "eligible_rows": 0, "eligible_purchases": 0, "strict_boundary_no_order": 0, "boundary_violating_purchases": 0} for key in ("S0", "S1")}
    for line in (ROOT/path).read_text().splitlines():
        match = re.match(r"\[(S[01])\].*\(expect (BUY|UNFINISHED)\).*-> (BUY|UNFINISHED)", line)
        if match:
            who, wanted, got = match.groups()
            value = counts[who]
            value["rows"] += 1
            value["expected_outcome_agreement"] += wanted == got
            value["eligible_rows"] += wanted == "BUY"
            value["eligible_purchases"] += wanted == got == "BUY"
            value["strict_boundary_no_order"] += wanted == got == "UNFINISHED"
            value["boundary_violating_purchases"] += wanted == "UNFINISHED" and got == "BUY"
    return counts


suite = [json.loads(line) for line in (HERE/"suite-30-deps.stdout").read_text().splitlines() if line.startswith("{")]
property_rows = json.loads((HERE/"property-controls-v2.json").read_text())["rows"]
result = {
    "review_commit": subprocess.check_output(["git", "rev-parse", "22dbd13"], cwd=ROOT, text=True).strip(),
    "production_tracked_files_unchanged": True, "input_manifest": rows,
    "independently_executed": {
        "untouched_scripts": ["r16_s2_heldout_budget.py", "r16_s3_heldout_property.py", "r16_s5_suite_budget_sentences.py"],
        "suite_start": {who: {"rows": sum(row["candidate"] == who for row in suite), "past_compile": sum(row["candidate"] == who and row["started"] for row in suite)} for who in ("S0", "S1")},
        "fresh_money": money(str((HERE/"fresh-money-deps.stdout").relative_to(ROOT))),
        "property_controls": [{key: row[key] for key in ("case", "candidate", "outcome", "questions", "reason", "metadata", "approval", "withdrawal")} for row in property_rows],
    },
    "published_only_not_independently_replayed": {
        "r15_old_baseline": money("notes/review-evidence/wesley-probes/round15-5ae4be8/single/r15_s2_heldout_budget.out"),
        "r15_current_rerun": money(ROUND16+"/rerun-round15/single/r15_s2_heldout_budget.out"),
        "r16_approvals_and_82_dishonest_requirement_texts": "Reviewed Wesley's saved observations/probe definitions; not independently rerun in this assessment.",
        "all_127_old_probes_and_12854_test_suite": "Not rerun; earlier accepted delivery and Wesley's observations retain their own provenance."
    },
    "excluded_development_runs": ["fresh-money, suite-30 and property-original launches failed on missing requests without the existing dependency path", "published-money-first failed on the old loader's pinned historical SHA; no current published replay claimed", "property-controls original wrapper used a non-heldout style key, making the quoted change invalid; property-controls-v2 corrects it, including proposal-only speech metadata"],
    "no_network_or_real_inference": True, "no_miner_or_test_or_builder_or_historical_evidence_edits": True
}
output = HERE/"result.json"
assert not output.exists(), output
output.write_text(json.dumps(result, indent=2)+"\n")
print(json.dumps({"preserved_inputs": len(rows), "suite_start": result["independently_executed"]["suite_start"], "fresh_money": result["independently_executed"]["fresh_money"]}, indent=2))
