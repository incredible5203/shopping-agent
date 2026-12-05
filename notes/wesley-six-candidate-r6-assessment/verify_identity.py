"""Authenticate the reviewed six files and prior delivery without executing them."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import prepare_miners as build


def record(path):
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest()}


def main():
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    previous = json.loads((ROOT / "notes/six-candidate-r5-remediation/manifest.json").read_bytes())
    for row in previous["files"]:
        assert record(ROOT / row["path"]) == row, row["path"]
    candidates = []
    for row in inventory["candidates"]:
        source = ROOT / row["source"]["path"]
        artifact = ROOT / row["artifact"]
        payload = source.read_bytes()
        assert payload == artifact.read_bytes()
        for path in (source, artifact):
            committed = subprocess.check_output(
                ["git", "show", "6a2e845:" + str(path.relative_to(ROOT))], cwd=ROOT)
            assert committed == path.read_bytes()
        preflight = build.preflight_source(payload)
        assert preflight == row["preflight"]
        model = build.validate_model_contract(payload)
        assert model == row["inference_policy"]
        constants = {node.targets[0].id: ast.literal_eval(node.value)
                     for node in ast.parse(payload).body
                     if isinstance(node, ast.Assign) and len(node.targets) == 1
                     and isinstance(node.targets[0], ast.Name)
                     and node.targets[0].id in ("BUILD_FAMILY", "IMPLEMENTATION_ID")}
        assert constants == {"BUILD_FAMILY": row["family"],
                             "IMPLEMENTATION_ID": row["implementation_id"]}
        candidates.append({"family": row["family"], "slot": row["slot"],
                           "implementation_id": row["implementation_id"],
                           "source": str(source.relative_to(ROOT)),
                           "artifact": str(artifact.relative_to(ROOT)),
                           "bytes": preflight["bytes"], "sha256": preflight["sha256"],
                           "model_contract_valid": True})
    assert len(candidates) == 6
    result = json.loads((ROOT / "notes/six-candidate-r5-remediation/artifact-suite-result.json").read_bytes())
    assert result["exit_code"] == 0
    assert result["totals"] == {"tests": 5924, "failures": 0, "errors": 0, "skipped": 0}
    for key in ("stdout", "junit"):
        assert record(ROOT / result[key]["path"]) == result[key]
    report = {"valid": True, "review_commit": "ad1bc90abf92de1a95741a5de8f855a69c98a226",
              "reviewed_delivery": "6a2e845", "committed_build_inputs": inventory["source_commit"],
              "previous_delivery_bound_files_unchanged": len(previous["files"]),
              "historical_artifact_suite": result["totals"], "candidates": candidates,
              "scope": "Read-only identity, AST, model-contract and prior-evidence authentication. The 5924-case suite is historical, not rerun in this assessment."}
    (OUT / "identity.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"valid": True, "candidates": len(candidates),
                      "unchanged_prior_bound_files": len(previous["files"]),
                      "historical_tests": 5924}))


if __name__ == "__main__":
    main()
