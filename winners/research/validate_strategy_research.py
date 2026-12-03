"""Validate research coverage, public-result joins and manual-review provenance."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(path):
    return json.loads(path.read_text())


manifest = read(ROOT / "manifest.json")
taxonomy = read(HERE / "strategy-taxonomy.json")
expected = {r["race_id"]: r for r in manifest["races"]}
actual = {r["race_id"]: r for r in taxonomy["races"]}
assert len(taxonomy["races"]) == len(actual) == 232
assert set(actual) == set(expected)
assert sum(r["status"] == "RACE_COMPLETE" for r in actual.values()) == 227
for rid, row in actual.items():
    assert row["suite_id"] == expected[rid]["suite_id"]
    assert row["race_number"] == expected[rid]["race_number"]
    if row["status"] != "RACE_COMPLETE":
        assert row["macro_classification"] == "cancelled"
        assert not row["recorded_api_winner"]["agent_version_id"]
        continue
    progress = read(HERE / "race-progress" / (rid + ".json"))
    assert progress["agent_version_id"] == expected[rid]["winner_agent_version_id"]
    assert progress["problems"]
    assert all(p.get("race_id") == rid and p.get("phase") == "RACE" for p in progress["problems"])
    assert sum(row["family_counts"].values()) == len(progress["problems"])
    assert row["product_attribute_priority"] == "unknown_unreleased_request"
performance = read(HERE / "family-performance.json")
checks = [c for record in performance["records"] for c in record["run_score_reconstruction"]]
assert checks and all(c["matches_rounding"] for c in checks)
assert all(c["expected_items"] == c["persisted_items"] for c in checks)
public = read(HERE / "public-request-taxonomy.json")
source = read(ROOT / "raw" / "suite-160-problems.json")
assert {t["task_id"] for t in public["tasks"]} == {t["task_id"] for t in source["qualifying_tasks"]}
assert public["counts"] == {"single": 23, "multi": 7}
review = read(HERE / "destroyer-functional-review.json")
assert hashlib.sha256((ROOT / review["source_path"]).read_bytes()).hexdigest() == review["source_sha256"]
assert review["source_executed"] is False
print(f"232 race joins, 227 released progress matrices, {len(checks)} run-score reconstructions, 30 public request annotations and Destroyer source provenance verified.")
