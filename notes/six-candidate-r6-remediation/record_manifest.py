"""Bind the final six candidates, tests and new repair evidence without cycles."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = Path(__file__).resolve().parent


def record(path):
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}


def main():
    # Recheck the authenticated original bytes at manifest time rather than
    # trusting a preservation report produced before a possible later edit.
    subprocess.check_call(["python3", str(DIRECTORY / "verify_preservation.py")], cwd=ROOT)
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    preservation = json.loads((DIRECTORY / "preservation.json").read_bytes())
    frozen = json.loads((DIRECTORY / "source-freeze.json").read_bytes())
    invocation = json.loads((DIRECTORY / "artifact-suite-invocation.json").read_bytes())
    assert invocation["source_commit"] == inventory["source_commit"]
    assert invocation["environment"]["ORO_PARITY_ARTIFACTS"] == "1"
    assert invocation["argv"] == ["python3", "-m", "pytest", "-q", "tests", "--tb=short", "--junitxml=notes/six-candidate-r6-remediation/full-suite.xml", "-o", "junit_family=legacy"]
    for row in invocation["artifacts"] + invocation["test_inputs"]:
        assert record(ROOT / row["path"]) == row
    assert {row["path"] for row in invocation["artifacts"]} == {row["artifact"] for row in inventory["candidates"]}
    assert {row["path"] for row in invocation["test_inputs"]} == {str(path.relative_to(ROOT)) for path in (ROOT / "tests").glob("*.py")}
    assert preservation["valid"] and not preservation["violations"]
    assert len(inventory["candidates"]) == 6
    current_sources = [record(ROOT / row["source"]["path"]) for row in inventory["candidates"]]
    assert sorted(current_sources, key=lambda row: row["path"]) == frozen["sources"]
    preserved_candidates = {row["artifact"]: row for row in preservation["candidates"]}
    for candidate in inventory["candidates"]:
        source = ROOT / candidate["source"]["path"]
        artifact = ROOT / candidate["artifact"]
        source_record, artifact_record = record(source), record(artifact)
        assert source_record == candidate["source"]
        committed = subprocess.check_output(["git", "show", inventory["source_commit"] + ":" + candidate["source"]["path"]], cwd=ROOT)
        assert committed == source.read_bytes()
        assert source.read_bytes() == artifact.read_bytes()
        assert artifact_record["bytes"] == candidate["preflight"]["bytes"] < 900000
        assert artifact_record["sha256"] == candidate["preflight"]["sha256"]
        preserved = preserved_candidates[candidate["artifact"]]
        assert artifact_record["sha256"] == preserved["sha256"] and artifact_record["bytes"] == preserved["bytes"]
        assert candidate["development_baseline"] == preserved["development_baseline"]
    completed = json.loads((DIRECTORY / "artifact-suite-result.json").read_bytes())
    assert completed["exit_code"] == 0
    assert completed["junit"] == record(DIRECTORY / "full-suite.xml")
    assert completed["stdout"] == record(DIRECTORY / "full-suite.out")
    tree = ET.parse(DIRECTORY / "full-suite.xml").getroot()
    suites = tree.findall("testsuite") if tree.tag == "testsuites" else [tree]
    totals = {key: sum(int(suite.get(key, "0")) for suite in suites) for key in ("tests", "failures", "errors", "skipped")}
    assert totals["tests"] > 5924 and totals["failures"] == totals["errors"] == totals["skipped"] == 0
    new_test_names = ("test_single_r6_remediation", "test_multi_r6_remediation", "test_mixed_r6_remediation")
    new_counts = {name: sum(case.get("classname", "").split(".")[-1] == name for case in tree.iter("testcase")) for name in new_test_names}
    assert totals["tests"] == 5924 + sum(new_counts.values())
    public_fixture = ROOT / "../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json"
    public_bytes = public_fixture.read_bytes()
    paths = {ROOT / "notes/six-candidate-r6-remediation.md", ROOT / "miners/six-candidates.json", ROOT / "miners/registry.json"}
    paths.update(path for path in DIRECTORY.rglob("*") if path.is_file() and path != DIRECTORY / "manifest.json" and "__pycache__" not in path.parts)
    paths.update(ROOT / row["source"]["path"] for row in inventory["candidates"])
    paths.update(ROOT / row["artifact"] for row in inventory["candidates"])
    paths.update(ROOT / row["after"]["path"] for row in preservation["authorized_changes"])
    paths.update(ROOT / "tests" / name for name in ("r3_tf6_world.py", "test_r3_recorded_tf6.py", "test_single_r6_remediation.py", "test_multi_r6_remediation.py", "test_mixed_r6_remediation.py"))
    manifest = {
        "schema_version": 1,
        "status": "implemented_and_verified_offline",
        "starting_commit": preservation["starting_commit"],
        "committed_build_inputs": inventory["source_commit"],
        "branch": subprocess.check_output(["git", "symbolic-ref", "--short", "HEAD"], cwd=ROOT, text=True).strip(),
        "candidate_count": 6,
        "generated_artifact_suite": {"environment": "ORO_PARITY_ARTIFACTS=1", **totals, "new_cases_by_module": new_counts},
        "public_tf6_fixture": {"path": "../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json", "bytes": len(public_bytes), "sha256": hashlib.sha256(public_bytes).hexdigest()},
        "preservation": {key: preservation[key] for key in ("original_file_count", "unchanged_original_count", "authorized_changed_original_count", "development_baseline_identity_preserved", "public_reference")},
        "held_out_corpus": "No future reviewer-held-out corpus was inspected; published probes are development evidence.",
        "scope": "Actual entrypoints under scripted offline proxies and read-only static checks. No live inference, wallet operation, registration, submission, external message or push. No live performance or server-acceptance guarantee.",
        "files": [record(path) for path in sorted(paths)],
    }
    assert manifest["branch"] == "master"
    (DIRECTORY / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"status": manifest["status"], "bound_files": len(manifest["files"]), "suite": totals}))


if __name__ == "__main__":
    main()
