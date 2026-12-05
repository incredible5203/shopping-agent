"""Authenticate the R10 repair against its immutable starting Git inventory."""
from __future__ import annotations

import argparse
import ast
import datetime
import hashlib
import json
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ALLOWED = {"AGENTS.md", "miners/registry.json", "miners/six-candidates.json",
           "prepare_miners.py", "prepare_six_miners.py", "tests/test_mixed_alternate_contracts.py"}
for family, folder in (("single_precision", "01_single_precision"),
                       ("multi_optimizer", "02_multi_optimizer"),
                       ("mixed_adaptive", "03_mixed_adaptive")):
    ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py"))
    ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def mode(path):
    return "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"


def identity(data):
    tree = ast.parse(data.decode("utf-8", errors="strict"))
    policy = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
    name = next(n.value.value for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))
    return name, sha(ast.dump(policy, include_attributes=False).encode())


def before():
    start = git("rev-parse", "HEAD").decode().strip()
    assert start.startswith("4d7b288")
    rows, concurrent = [], []
    for entry in git("ls-files", "--stage", "-z").decode().split("\0"):
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        expected_mode, blob, stage = metadata.split()
        assert stage == "0"
        path = ROOT / name
        data = path.read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if actual != blob or mode(path) != expected_mode:
            assert name in ALLOWED, "Unapproved starting edit: " + name
            data = git("show", start + ":" + name)
            concurrent.append(name)
        rows.append({"path": name, "git_blob": blob, "mode": expected_mode,
                     "bytes": len(data), "sha256": sha(data)})
    manifest = json.loads(git("show", start + ":miners/six-candidates.json"))
    targets = []
    for row in manifest["candidates"]:
        source, artifact = row["source"]["path"], row["artifact"]
        data = git("show", start + ":" + source)
        assert data == git("show", start + ":" + artifact)
        name, policy = identity(data)
        targets.append({"source": source, "artifact": artifact, "identity": name,
                        "bytes": len(data), "sha256": sha(data), "model_policy_ast_sha256": policy})
    matrix = ROOT / "notes/six-candidate-specialization-update/matrix-final.json"
    matrix_data = json.loads(matrix.read_text())
    adapter = ROOT / "notes/six-candidate-specialization-update/development_matrix.py"
    assert matrix_data["source_sha256"] == sha(adapter.read_bytes())
    assert {r["sha256"] for r in matrix_data["results"]} == {r["sha256"] for r in targets}
    record = {"starting_commit": start, "captured_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "inventory_kind": "Original Git objects, not a pre-edit filesystem snapshot; parallel authorized edits are listed separately.",
              "already_started_authorized_edits": concurrent, "original_files": rows, "targets": targets,
              "control_matrix": {"path": str(matrix.relative_to(ROOT)), "sha256": sha(matrix.read_bytes()),
                                 "runs": len(matrix_data["results"]), "adapter_sha256": sha(adapter.read_bytes())}}
    with (HERE / "before.json").open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"original_files": len(rows), "targets": len(targets), "already_started_edits": concurrent}))


def final(record_output):
    initial = json.loads((HERE / "before.json").read_text())
    changed = []
    for row in initial["original_files"]:
        path = ROOT / row["path"]
        data = path.read_bytes()
        if sha(data) != row["sha256"] or mode(path) != row["mode"]:
            assert row["path"] in ALLOWED, "Protected original changed: " + row["path"]
            changed.append(row["path"])
    for name in ("prepare_miners.py", "prepare_six_miners.py"):
        expected = git("show", initial["starting_commit"] + ":" + name).decode()
        for prefix in ("single_precision.verification_fsm.", "multi_optimizer.constraint_table.", "mixed_adaptive.orchestrator."):
            expected = expected.replace(prefix + "v13", prefix + "v14")
        for prefix in ("single_precision.obligation_graph.", "multi_optimizer.basket_frontier.", "mixed_adaptive.transaction_workflow."):
            expected = expected.replace(prefix + "v11", prefix + "v12")
        assert (ROOT / name).read_text() == expected, "Builder changed beyond identity selectors: " + name
    name = "tests/test_mixed_alternate_contracts.py"
    expected = git("show", initial["starting_commit"] + ":" + name).decode().replace(
        "mixed_adaptive.transaction_workflow.v11", "mixed_adaptive.transaction_workflow.v12")
    assert (ROOT / name).read_text() == expected
    guide = git("show", initial["starting_commit"] + ":AGENTS.md")
    assert (ROOT / "AGENTS.md").read_bytes().startswith(guide), "Historical guidance changed"
    targets = []
    for row in initial["targets"]:
        source, artifact = ROOT / row["source"], ROOT / row["artifact"]
        data = source.read_bytes()
        assert data == artifact.read_bytes() and 0 < len(data) < 900000
        name, policy = identity(data)
        expected_name = row["identity"].rsplit(".", 1)[0] + (".v12" if source.name == "alternate.py" else ".v14")
        assert name == expected_name and policy == row["model_policy_ast_sha256"]
        targets.append({"source": row["source"], "artifact": row["artifact"], "identity": name,
                        "bytes": len(data), "sha256": sha(data), "unchanged_model_policy_ast_sha256": policy})
    public = ROOT.parents[1] / "public/oro"
    assert git("rev-parse", "HEAD", cwd=public).decode().strip() == "cded183d1f67b74677a2e5600734a5b1064f9e90"
    assert not git("status", "--porcelain", cwd=public).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    report = {"head": git("rev-parse", "HEAD").decode().strip(), "starting_commit": initial["starting_commit"],
              "original_files_checked": len(initial["original_files"]), "authorized_original_changes": sorted(changed),
              "all_six_source_artifact_bytes_equal": True, "public_reference_clean_and_pinned": True, "targets": targets}
    if record_output:
        with (HERE / "final-checkpoint.json").open("x") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    else:
        assert json.loads((HERE / "final-checkpoint.json").read_text())["targets"] == targets
    print(json.dumps({"original_files_checked": len(initial["original_files"]), "targets": len(targets)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("before", "final"))
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    before() if args.stage == "before" else final(args.record)
