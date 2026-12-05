"""Verify assessment-only preservation and static independence observations."""
from __future__ import annotations

import ast
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from snapshot_inputs import START, DELIVERY, ROOT, OUT, tree


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def constants(raw):
    return {node.value for node in ast.walk(ast.parse(raw))
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) >= 60}


def main(check_only=False):
    if not check_only:
        assert not (OUT / "preservation.json").exists()
        assert not (OUT / "independence.json").exists()
    before = json.loads((OUT / "before.json").read_bytes())
    assert before["starting_commit"] == START and before["reviewed_delivery"] == DELIVERY
    objects = tree(START)
    assert len(objects) == before["original_file_count"] == 5287
    assert objects == {row["path"]: row["git_blob_sha1"] for row in before["original_files"]}
    authenticated = {}
    process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid in sorted(set(objects.values())):
            process.stdin.write((oid + "\n").encode())
            process.stdin.flush()
            actual_oid, kind, size = process.stdout.readline().split()
            assert actual_oid.decode() == oid and kind == b"blob"
            raw = process.stdout.read(int(size))
            assert len(raw) == int(size) and process.stdout.read(1) == b"\n"
            authenticated[oid] = {"bytes": len(raw), "sha256": sha(raw)}
    finally:
        process.stdin.close()
        process.stdout.close()
        assert process.wait() == 0
    violations = []
    for row in before["original_files"]:
        expected = authenticated[row["git_blob_sha1"]]
        assert expected == {key: row[key] for key in ("bytes", "sha256")}
        path = ROOT / row["path"]
        if not path.is_file() or path.is_symlink():
            violations.append(row["path"])
        else:
            raw = path.read_bytes()
            if len(raw) != expected["bytes"] or sha(raw) != expected["sha256"]:
                violations.append(row["path"])
    public = (ROOT / "../../public/oro").resolve()
    public_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=public, text=True).strip()
    public_status = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=public, text=True)
    assert public_head == "cded183d1f67b74677a2e5600734a5b1064f9e90" and not public_status
    old_manifest = json.loads((ROOT / "notes/six-candidate-r6-remediation/manifest.json").read_bytes())
    for row in old_manifest["files"]:
        raw = (ROOT / row["path"]).read_bytes()
        assert len(raw) == row["bytes"] and sha(raw) == row["sha256"], row["path"]
    assert old_manifest["generated_artifact_suite"]["tests"] == 6968
    registry = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    for row in registry["candidates"]:
        raw = (ROOT / row["artifact"]).read_bytes()
        assert raw == (ROOT / row["source"]["path"]).read_bytes()
        assert len(raw) == row["preflight"]["bytes"] < 900000
        assert sha(raw) == row["preflight"]["sha256"]
        assert raw == subprocess.check_output(["git", "show", DELIVERY + ":" + row["artifact"]], cwd=ROOT)
    preservation = {"valid": not violations, "starting_commit": START,
                    "authenticated_original_git_blobs": len(authenticated),
                    "original_file_count": len(objects), "unchanged_original_count": len(objects) - len(violations),
                    "authorized_changed_original_count": 0, "violations": violations,
                    "reviewed_candidates_unchanged": 6,
                    "unchanged_prior_delivery_bound_files": len(old_manifest["files"]),
                    "historical_artifact_suite": {"tests": 6968, "rerun_for_this_assessment": False},
                    "public_reference": {"commit": public_head, "clean": not public_status}}
    assert not violations
    if check_only:
        assert json.loads((OUT / "preservation.json").read_bytes()) == preservation
    else:
        (OUT / "preservation.json").write_text(json.dumps(preservation, indent=2) + "\n")
    pairs = []
    for family in ("01_single_precision", "02_multi_optimizer", "03_mixed_adaptive"):
        paths = ["miners/" + family + "/" + name for name in ("agent.py", "agent_v1.py")]
        current = [constants((ROOT / name).read_bytes()) for name in paths]
        old = [constants(subprocess.check_output(["git", "show", "6a2e845:" + name], cwd=ROOT)) for name in paths]
        shared_now, shared_before = current[0] & current[1], old[0] & old[1]
        pairs.append({"family": family, "current_shared_constants": len(shared_now),
                      "previous_6a2e845_shared_constants": len(shared_before),
                      "new_shared_constants": sorted(shared_now - shared_before),
                      "scope": "AST string constants >=60 characters; own historical miner source parsed only, no execution. Review signal, not server integrity determination."})
    report = {"pairs": pairs, "server_threshold_known": False,
              "qualification": "Correlated observed boundary failures warrant functional diversity. Shared helper constants alone do not prove full-engine copying, live underperformance, or server rejection."}
    if check_only:
        assert json.loads((OUT / "independence.json").read_bytes()) == report
    else:
        (OUT / "independence.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"preservation": preservation, "shared_constants": {row["family"]: row["current_shared_constants"] for row in pairs}}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Recompute and compare existing reports without writing.")
    main(check_only=parser.parse_args().check)
