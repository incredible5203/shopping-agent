"""Authenticate fourth-repair preservation against the immutable starting tree."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = Path(__file__).resolve().parent
FAMILIES = {
    "single_precision": "01_single_precision",
    "multi_optimizer": "02_multi_optimizer",
    "mixed_adaptive": "03_mixed_adaptive",
}
ALLOWED = {
    "AGENTS.md", "prepare_miners.py", "prepare_six_miners.py",
    "miners/registry.json", "miners/six-candidates.json",
    "tests/test_mixed_alternate_contracts.py",
}
for family, folder in FAMILIES.items():
    ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py", "README.md", "ALTERNATE.md"))
    ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd)


def main():
    before_path = EVIDENCE / "before.json"
    before = json.loads(before_path.read_bytes())
    start = before["starting_commit"]
    assert start == "3eb15a75931a9a8c535152cc3806c599ab06a16e"
    tree = git("rev-parse", start + "^{tree}").decode().strip()
    assert tree == before["starting_tree"]
    objects = {}
    for row in git("ls-tree", "-rz", "--full-tree", start).split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        _, kind, oid = metadata.split()
        assert kind == b"blob"
        objects[name.decode()] = oid.decode()
    original = before["original_files"]
    assert len(original) == before["original_file_count"] == len(objects) == 4333
    assert {row["path"]: row["git_blob_sha1"] for row in original} == objects
    # Authenticate the snapshot's SHA-256/size metadata against real immutable
    # Git objects; retaining an old oid label cannot bless rewritten expectations.
    authenticated = {}
    process = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid in sorted(set(objects.values())):
            process.stdin.write((oid + "\n").encode())
            process.stdin.flush()
            actual_oid, kind, size = process.stdout.readline().split()
            assert actual_oid.decode() == oid and kind == b"blob"
            payload = process.stdout.read(int(size))
            assert len(payload) == int(size) and process.stdout.read(1) == b"\n"
            authenticated[oid] = {"bytes": len(payload), "sha256": sha(payload)}
    finally:
        process.stdin.close()
        process.stdout.close()
        assert process.wait() == 0
    assert len(authenticated) == before["authenticated_git_blob_count"] == 3724
    for row in original:
        assert authenticated[row["git_blob_sha1"]] == {key: row[key] for key in ("bytes", "sha256")}
    # The sole existing-test edit selects the new current revision; every
    # behavioral assertion remains byte-identical to the starting witness.
    selector = "tests/test_mixed_alternate_contracts.py"
    previous_test = git("show", start + ":" + selector)
    expected_test = previous_test.replace(b"mixed_adaptive.transaction_workflow.v4'", b"mixed_adaptive.transaction_workflow.v5'")
    assert expected_test != previous_test
    assert (ROOT / selector).read_bytes() == expected_test
    unchanged, changed, violations = [], [], []
    for row in original:
        path = ROOT / row["path"]
        if not path.is_file() or path.is_symlink():
            violations.append({"path": row["path"], "reason": "missing or symlink"})
            continue
        payload = path.read_bytes()
        current = {"path": row["path"], "bytes": len(payload), "sha256": sha(payload)}
        if current["bytes"] == row["bytes"] and current["sha256"] == row["sha256"]:
            unchanged.append(row["path"])
        elif row["path"] in ALLOWED:
            changed.append({"before": row, "after": current})
        else:
            violations.append({"path": row["path"], "reason": "unauthorized original-path change", "before": row, "after": current})
    public = (ROOT / "../../public/oro").resolve()
    public_commit = git("rev-parse", "HEAD", cwd=public).decode().strip()
    public_status = git("status", "--porcelain", "--untracked-files=all", cwd=public).decode()
    assert public_commit == "cded183d1f67b74677a2e5600734a5b1064f9e90" and not public_status
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    original_inventory = json.loads(git("show", start + ":miners/six-candidates.json"))
    assert before["candidate_inventory"] == original_inventory
    old = {(row["family"], row["slot"]): row for row in original_inventory["candidates"]}
    candidates = []
    for row in inventory["candidates"]:
        previous = old[(row["family"], row["slot"])]
        assert row["development_baseline"] == previous["development_baseline"]
        artifact = (ROOT / row["artifact"]).read_bytes()
        source = (ROOT / row["source"]["path"]).read_bytes()
        assert artifact == source and len(artifact) < 900000
        baseline = (ROOT / row["development_baseline"]["artifact"]).read_bytes()
        assert sha(baseline) == row["development_baseline"]["sha256"]
        candidates.append({"artifact": row["artifact"], "bytes": len(artifact), "sha256": sha(artifact),
                           "development_baseline": row["development_baseline"],
                           "baseline_bytes": len(baseline), "byte_delta_from_frozen_base": len(artifact) - len(baseline),
                           "same_bytes_as_base": artifact == baseline,
                           "performance_comparison": "not measured"})
    report = {"valid": not violations, "starting_commit": start, "starting_tree": tree,
              "before_inventory_sha256": sha(before_path.read_bytes()), "original_file_count": len(original),
              "authenticated_original_git_blobs": len(authenticated),
              "unchanged_original_count": len(unchanged), "authorized_changed_original_count": len(changed),
              "unchanged_original_paths": unchanged, "authorized_changes": changed, "violations": violations,
              "public_reference": {"commit": public_commit, "clean": not public_status},
              "development_baseline_identity_preserved": True, "candidates": candidates}
    (EVIDENCE / "preservation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("valid", "original_file_count", "unchanged_original_count", "authorized_changed_original_count", "violations")}))
    assert not violations


if __name__ == "__main__":
    main()
