"""Bind final MIXED assessment files and validate corrected semantic coverage."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMMIT = "4586ac8aac32a320451a05a187db7ef705c76997"

def bound(path):
    data = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

def new(path, value):
    with path.open("x") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

original = ROOT / "notes/review-evidence/wesley-probes/round14-0e4b26d/mixed/r14_x2_dishonest_labels.out"
published = []
for line in original.read_text().splitlines():
    try:
        row = json.loads(line)
    except ValueError:
        continue
    if isinstance(row, dict) and "candidate" in row:
        published.append(row)
new(HERE / "published-split-audit.json", {"original": bound(original), "rows": len(published), "surfaced_errors": [row for row in published if row.get("error")], "qualification": "Published X0 rows omit interpretation logs and catch the adapter assertion as unusable inference. New complete logs demonstrate no semantic row was consumed in the affected split cases."})

rows = {mode: [json.loads(line) for line in (HERE / (mode + "-results.jsonl")).read_text().splitlines()] for mode in ("source", "artifact")}
assert len(rows["source"]) == len(rows["artifact"]) == 706
assert [{key: value for key, value in row.items() if key != "mode"} for row in rows["source"]] == [{key: value for key, value in row.items() if key != "mode"} for row in rows["artifact"]]
corrected = json.loads((HERE / "corrected-split-coverage.json").read_text())["results"]
assert len(corrected) == 16
initial_failures = []
coverage = []
for mode, mode_rows in rows.items():
    invalid = [row for row in mode_rows if row["group"] == "dishonest_approval" and (row["error"] or not row["interpretations"])]
    assert len(invalid) == 8 and sum(bool(row["error"]) for row in invalid) == 4
    initial_failures.extend({key: row.get(key) for key in ("mode", "candidate", "shape", "round", "text", "error")} for row in invalid)
    for candidate in ("X0", "X1"):
        for shape in ("whole", "split", "whole_complete", "split_complete"):
            valid = {row["text"]: row for row in mode_rows if row["group"] == "dishonest_approval" and row["candidate"] == candidate and row["shape"] == shape and not row["error"] and row["interpretations"]}
            supplements = [row for row in corrected if row["mode"] == mode and row["candidate"] == candidate and row["shape"] == shape]
            for row in supplements:
                assert row["text"] not in valid and not row["error"] and row["interpretations"]
                valid[row["text"]] = row
            assert len(valid) == 58 and not any(row["bought"] for row in valid.values())
            coverage.append({"mode": mode, "candidate": candidate, "shape": shape, "valid_semantic_cases": len(valid), "supplemental_cases": len(supplements), "purchases": 0})

original_paths = [ROOT / "implementations/mixed_adaptive/agent.py", ROOT / "implementations/mixed_adaptive/alternate.py", ROOT / "miners/03_mixed_adaptive/agent.py", ROOT / "miners/03_mixed_adaptive/agent_v1.py", ROOT / "miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r8.md", ROOT / "notes/wesley-six-candidate-r4-assessment/mixed/probe.py", *sorted((ROOT / "notes/review-evidence/wesley-probes/round14-0e4b26d").glob("*.py")), *sorted((ROOT / "notes/review-evidence/wesley-probes/round14-0e4b26d/mixed").glob("*")), ROOT / "tests/test_mixed_r5_remediation.py", ROOT / "tests/test_mixed_r6_remediation.py", ROOT / "tests/test_mixed_r7_remediation.py", ROOT / "tests/test_mixed_round4_remediation.py", ROOT / "tests/test_mixed_alternate_contracts.py"]
original_records = []
for path in original_paths:
    if not path.is_file():
        continue
    relative = str(path.relative_to(ROOT))
    data = subprocess.run(["git", "show", COMMIT + ":" + relative], cwd=ROOT, check=True, capture_output=True).stdout
    assert data == path.read_bytes(), relative
    original_records.append(bound(path))
assert (ROOT / "implementations/mixed_adaptive/agent.py").read_bytes() == (ROOT / "miners/03_mixed_adaptive/agent.py").read_bytes()
assert (ROOT / "implementations/mixed_adaptive/alternate.py").read_bytes() == (ROOT / "miners/03_mixed_adaptive/agent_v1.py").read_bytes()
gates = []
for mode in ("source", "artifact"):
    suite = ET.parse(HERE / (mode + "-protected.xml")).getroot().find("testsuite")
    counts = {key: int(suite.attrib[key]) for key in ("tests", "errors", "failures", "skipped")}
    assert counts == {"tests": 32, "errors": 0, "failures": 0, "skipped": 0}
    gates.append({"mode": mode, **counts})
for path in HERE.glob("*.py"):
    ast.parse(path.read_text(), filename=str(path))
for path in HERE.glob("*.json"):
    json.loads(path.read_text())
files = [bound(path) for path in sorted(HERE.rglob("*")) if path.is_file()]
files.append(bound(HERE.parent / "mixed.md"))
report = {"assessed_commit": COMMIT, "assessment_only": True, "initial_attempts": 1412, "initial_invalid_protocol_rows": initial_failures, "corrected_supplemental_attempts": 16, "source_artifact_initial_rows_agree": True, "corrected_safety_coverage": coverage, "focused_gates": gates, "original_inputs_unchanged": original_records, "files": files, "index_excludes_itself": True, "limits": ["Scripted offline observations, not live inference or race scoring.", "Initial fixture failures remain preserved; only source-valid initial rows plus corrected supplemental rows support split safety."]}
new(HERE / "evidence-index.json", report)
print(json.dumps({"new_files_bound": len(files), "original_paths_authenticated": len(original_records), "corrected_semantic_rows": sum(row["valid_semantic_cases"] for row in coverage), "focused_tests": sum(row["tests"] for row in gates)}))
