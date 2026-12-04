"""Read-only identity, contract and preservation audit for the v1 assessment.

Run with Python from any directory. No miner or winner source is executed.
The JSON output is deliberately separate from historical validation reports.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT.parents[1] / "public/oro"
sys.path.insert(0, str(ROOT))
import prepare_miners as build
import verify_strategy_delivery as delivery


def binding(path: Path, base: Path) -> dict:
    payload = path.read_bytes()
    return {"path": str(path.relative_to(base)), "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}


def main() -> None:
    manifest = json.loads((ROOT / "miners/review-candidates-v1.json").read_bytes())
    candidates = []
    for row in manifest["entries"]:
        path = ROOT / row["artifact"]
        payload = path.read_bytes()
        assert payload == (ROOT / row["active_artifact"]).read_bytes() == build.bundle(row["family"])
        assert build.preflight_source(payload) == row["preflight"]
        assert build.validate_model_contract(payload) == row["inference_policy"]
        candidates.append({"family": row["family"], **binding(path, ROOT)})
    checkpoint = json.loads((ROOT / "notes/semantic-recovery-update/manifest.json").read_bytes())
    for row in checkpoint["files"]:
        assert binding(ROOT / row["path"], ROOT) == row, row["path"]
    verified = delivery.verify()
    assert verified["valid"]
    fixtures = []
    for name in ("TF5-ranking-200000.json", "TF6-recovery-200000.json"):
        path = PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes" / name
        episode = json.loads(path.read_bytes())["episode"]
        tools = {row["function"]["name"]: row["function"] for row in episode["bootstrap"]["policy_view"]["tools"]}
        observations = [row["payload"] for row in episode["ledger"] if row["kind"] == "observation"]
        carts = [row["cart"] for row in observations if isinstance(row, dict) and isinstance(row.get("cart"), list)]
        fixtures.append({
            "file": binding(path, PUBLIC),
            "provenance": episode["provenance"],
            "add_to_cart": tools["add_to_cart"],
            "inspect_cart": tools["inspect_cart"],
            "place_test_order": tools["place_test_order"],
            "add_declares_quantity": "quantity" in tools["add_to_cart"]["parameters"]["properties"],
            "nonempty_observed_cart_rows": sum(len(cart) for cart in carts),
            "observed_cart_rows_with_quantity": sum("quantity" in row for cart in carts for row in cart),
            "parent_variant_record_observed": any(isinstance(row, dict) and "facts" in row and "variants" in row for row in observations),
            "stockout_event_observed": any(isinstance(row, dict) and "stockout" in json.dumps(row.get("market_event", {})) for row in observations),
        })
    contracts = ["docs/miner-guide.md", "subnet/validator/session_registry.py", "subnet/tests/world_pack_fixture.py"]
    report = {
        "assessment_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "review_delivery_commit": "16a1062",
        "scope": "Read-only hash/static audit of our candidates and public contracts; no agent execution, network or paid inference.",
        "candidates": candidates,
        "checkpoint_bindings_unchanged": len(checkpoint["files"]),
        "delivery_verifier_valid": verified["valid"],
        "active_families": verified["stats"]["prepared_families"],
        "public_contract_bindings": [binding(PUBLIC / name, PUBLIC) for name in contracts],
        "recorded_fixtures": fixtures,
        "contract_limits": [
            "The miner guide's don't-run guarantee names unknown tools, invalid arguments and budget rejection; it does not classify every arbitrary business error object.",
            "SessionRegistry forwards the runtime observation and session.finished independently; finished:false alone does not establish no order effect.",
            "Historical recorded fixtures establish observed tool shapes, not a universal contract or current live-world failure rate.",
        ],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
