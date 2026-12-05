"""Bind R12 source/build acceptance to immutable originals and exact test migrations."""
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
FAMILIES = (("single_precision", "01_single_precision"),
            ("multi_optimizer", "02_multi_optimizer"),
            ("mixed_adaptive", "03_mixed_adaptive"))
BASE_ALLOWED = {"AGENTS.md", "miners/registry.json", "miners/six-candidates.json",
                "prepare_miners.py", "prepare_six_miners.py"}
for family, folder in FAMILIES:
    BASE_ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py"))
    BASE_ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def transform(text, change):
    if change.get("function"):
        node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)
                    and n.name == change["function"])
        lines = text.splitlines(keepends=True)
        before = "".join(lines[node.lineno-1:node.end_lineno])
        assert before.count(change["old"]) == 1, (change["path"], change["function"])
        return "".join(lines[:node.lineno-1]) + before.replace(change["old"], change["new"]) + "".join(lines[node.end_lineno:])
    assert text.count(change["old"]) == 1, change["path"]
    return text.replace(change["old"], change["new"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("source", "final"))
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    initial = json.loads((HERE / "before.json").read_text())
    migration = json.loads((HERE / "approved-test-transforms.json").read_text())
    assert migration["starting_commit"] == initial["starting_commit"]
    allowed = BASE_ALLOWED | {row["path"] for row in migration["transforms"]}
    changed = []
    for row in initial["original_files"]:
        path = ROOT / row["path"]
        data = path.read_bytes()
        mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        if sha(data) != row["sha256"] or mode != row["mode"]:
            assert row["path"] in allowed, "Protected original changed: " + row["path"]
            changed.append(row["path"])
    for name in {row["path"] for row in migration["transforms"]}:
        expected = git("show", initial["starting_commit"] + ":" + name).decode()
        for change in migration["transforms"]:
            if change["path"] == name:
                expected = transform(expected, change)
        assert (ROOT / name).read_text() == expected, "Unauthorized test change: " + name
    for name in ("prepare_miners.py", "prepare_six_miners.py"):
        expected = git("show", initial["starting_commit"] + ":" + name).decode()
        for prefix in ("single_precision.verification_fsm.", "multi_optimizer.constraint_table.", "mixed_adaptive.orchestrator."):
            expected = expected.replace(prefix + "v15", prefix + "v16")
        for prefix in ("single_precision.obligation_graph.", "multi_optimizer.basket_frontier.", "mixed_adaptive.transaction_workflow."):
            expected = expected.replace(prefix + "v13", prefix + "v14")
        if name == "prepare_miners.py":
            expected = expected.replace("[current repair and validation record](../../notes/six-candidate-r7-remediation.md)",
                                        "[current repair and validation record](../../notes/six-candidate-r12-remediation.md)")
        assert (ROOT / name).read_text() == expected, "Unexpected builder change: " + name
    assert (ROOT / "AGENTS.md").read_bytes().startswith(git("show", initial["starting_commit"] + ":AGENTS.md"))
    targets = []
    for row in initial["targets"]:
        source, artifact = ROOT / row["source"], ROOT / row["artifact"]
        data = source.read_bytes()
        assert 0 < len(data) < 900000
        tree = ast.parse(data.decode("utf-8", errors="strict"))
        policy = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
        policy_hash = sha(ast.dump(policy, include_attributes=False).encode())
        assert policy_hash == row["model_policy_ast_sha256"], "Model policy changed: " + row["source"]
        name = next(n.value.value for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))
        expected_version = ".v14" if source.name == "alternate.py" else ".v16"
        original = ast.parse(git("show", initial["starting_commit"] + ":" + row["source"]).decode())
        old_name = next(n.value.value for n in original.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))
        assert name == old_name.rsplit(".", 1)[0] + expected_version
        if args.stage == "final":
            assert data == artifact.read_bytes(), "Generated source mismatch: " + row["artifact"]
        targets.append({"source": row["source"], "artifact": row["artifact"], "identity": name,
                        "bytes": len(data), "sha256": sha(data), "model_policy_ast_sha256": policy_hash})
    public = ROOT.parents[1] / "public/oro"
    assert git("rev-parse", "HEAD", cwd=public).decode().strip() == initial["public_reference"]
    assert not git("status", "--porcelain", cwd=public).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    result = {"starting_commit": initial["starting_commit"], "head": git("rev-parse", "HEAD").decode().strip(),
              "stage": args.stage, "original_files_checked": len(initial["original_files"]),
              "authorized_original_changes": sorted(changed), "model_policy_asts_unchanged": True,
              "all_six_source_artifact_bytes_equal": args.stage == "final",
              "public_reference_clean_and_pinned": True, "targets": targets}
    if args.record:
        output = HERE / (args.output or (args.stage + "-checkpoint.json"))
        assert output.resolve().is_relative_to(HERE)
        with output.open("x") as handle:
            json.dump(result, handle, indent=2)
            handle.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
