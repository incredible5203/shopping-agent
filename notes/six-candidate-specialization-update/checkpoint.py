"""Create-only authentication for common/final specialization checkpoints."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ALLOWED = {"AGENTS.md", "miners/registry.json", "miners/six-candidates.json",
           "tests/test_mixed_alternate_contracts.py", "prepare_miners.py", "prepare_six_miners.py"}
for family, folder in (("single_precision", "01_single_precision"),
                       ("multi_optimizer", "02_multi_optimizer"),
                       ("mixed_adaptive", "03_mixed_adaptive")):
    ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py"))
    ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args])


def digest(path):
    data = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("common", "final"))
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    before = json.loads((HERE / "before.json").read_text())
    changed = []
    for row in before["original_files"]:
        path = ROOT / row["path"]
        data = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        if (blob, mode) != (row["git_blob"], row["mode"]):
            assert row["path"] in ALLOWED, f"Protected original changed: {row['path']}"
            changed.append(row["path"])
    old_test = git("show", before["starting_commit"] + ":tests/test_mixed_alternate_contracts.py").decode()
    current_test = (ROOT / "tests/test_mixed_alternate_contracts.py").read_text()
    final_id = "v10" if args.stage == "common" else "v11"
    assert current_test == old_test.replace("mixed_adaptive.transaction_workflow.v9", "mixed_adaptive.transaction_workflow." + final_id)
    for filename in ("prepare_miners.py", "prepare_six_miners.py"):
        expected = git("show", before["starting_commit"] + ":" + filename).decode()
        primary_version = "v12" if args.stage == "common" else "v13"
        for prefix in ("single_precision.verification_fsm.", "multi_optimizer.constraint_table.", "mixed_adaptive.orchestrator."):
            expected = expected.replace(prefix + "v11", prefix + primary_version)
        for prefix in ("single_precision.obligation_graph.", "multi_optimizer.basket_frontier.", "mixed_adaptive.transaction_workflow."):
            expected = expected.replace(prefix + "v9", prefix + final_id)
        assert (ROOT / filename).read_text() == expected, "Builder changed beyond version selectors: " + filename
    targets = []
    for row in before["targets"]:
        source, artifact = ROOT / row["source"], ROOT / row["artifact"]
        data = source.read_bytes()
        assert 0 < len(data) < 900000
        assert artifact.read_bytes() == data, f"Stale artifact: {artifact}"
        tree = ast.parse(data)
        policy = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
        policy_hash = hashlib.sha256(ast.dump(policy, include_attributes=False).encode()).hexdigest()
        assert policy_hash == row["model_policy_ast_sha256"], f"Model policy changed: {source}"
        identity = next(n.value.value for n in tree.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))
        targets.append({"implementation_id": identity, "source": digest(source), "artifact": digest(artifact),
                        "unchanged_model_policy_ast_sha256": policy_hash})
    public = ROOT.parents[1] / "public/oro"
    assert git("rev-parse", "HEAD", cwd=public).decode().strip() == "cded183d1f67b74677a2e5600734a5b1064f9e90"
    assert not git("status", "--porcelain", cwd=public).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    report = {"stage": args.stage, "head": git("rev-parse", "HEAD").decode().strip(),
              "starting_commit": before["starting_commit"], "original_files_checked": len(before["original_files"]),
              "authorized_original_changes": sorted(changed), "public_reference_clean": True,
              "all_six_source_artifact_bytes_equal": True, "targets": targets}
    if args.record:
        with (HERE / f"{args.stage}-checkpoint.json").open("x") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    else:
        recorded = json.loads((HERE / f"{args.stage}-checkpoint.json").read_text())
        assert recorded["targets"] == targets
    print(json.dumps({"stage": args.stage, "targets": len(targets), "original_files_checked": len(before["original_files"])}))


if __name__ == "__main__":
    main()
