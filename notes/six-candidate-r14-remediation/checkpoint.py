"""Verify R14 input preservation, exact approved transforms and six policy ASTs."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAMILIES = (("single_precision", "01_single_precision"),
            ("multi_optimizer", "02_multi_optimizer"),
            ("mixed_adaptive", "03_mixed_adaptive"))
ALLOWED = {"AGENTS.md", "miners/registry.json", "miners/six-candidates.json",
           "prepare_miners.py", "prepare_six_miners.py"}
for family, folder in FAMILIES:
    ALLOWED.update(f"implementations/{family}/{name}" for name in ("agent.py", "alternate.py"))
    ALLOWED.update(f"miners/{folder}/{name}" for name in ("agent.py", "agent_v1.py", "README.md", "registry.json"))


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def transform(text, row):
    if row.get("function"):
        node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)
                    and n.name == row["function"])
        lines = text.splitlines(keepends=True)
        body = "".join(lines[node.lineno-1:node.end_lineno])
        assert body.count(row["old"]) == 1, row
        return "".join(lines[:node.lineno-1]) + body.replace(row["old"], row["new"]) + "".join(lines[node.end_lineno:])
    assert text.count(row["old"]) == 1, row
    return text.replace(row["old"], row["new"])


def identity(tree):
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))


def definitions(tree, prefix=""):
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + node.name
            result[name] = node
            if isinstance(node, ast.ClassDef):
                result.update(definitions(node, name + "."))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("source", "final"))
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    before = json.loads((HERE / "before.json").read_text())
    migrations = json.loads((HERE / "approved-test-transforms.json").read_text())
    assert migrations["starting_commit"] == before["starting_commit"]
    prospective = json.loads((HERE / "preimplementation-acceptance.json").read_text())
    for row in prospective["fixtures"]:
        path = ROOT / row["path"]
        assert path.stat().st_size == row["bytes"] and sha(path.read_bytes()) == row["sha256"], "Frozen acceptance changed: " + row["path"]
    allowed = ALLOWED | {row["path"] for row in migrations["transforms"]}
    changed = []
    for row in before["original_files"]:
        path = ROOT / row["path"]
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            data, mode = os.readlink(path).encode(), "120000"
        else:
            assert stat.S_ISREG(info.st_mode), row["path"]
            data = path.read_bytes()
            mode = "100755" if info.st_mode & 0o111 else "100644"
        digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if (len(data), digest, mode) != (row["bytes"], row["git_blob"], row["mode"]):
            assert row["path"] in allowed, "Protected original changed: " + row["path"]
            changed.append(row["path"])
    for name in {row["path"] for row in migrations["transforms"]}:
        expected = git("show", before["starting_commit"] + ":" + name).decode()
        for row in migrations["transforms"]:
            if row["path"] == name:
                expected = transform(expected, row)
        assert (ROOT / name).read_text() == expected, "Unauthorized test change: " + name
    for name in ("prepare_miners.py", "prepare_six_miners.py"):
        expected = git("show", before["starting_commit"] + ":" + name).decode()
        for prefix in ("single_precision.verification_fsm.", "multi_optimizer.constraint_table.", "mixed_adaptive.orchestrator."):
            expected = expected.replace(prefix + "v17", prefix + "v18")
        for prefix in ("single_precision.obligation_graph.", "multi_optimizer.basket_frontier.", "mixed_adaptive.transaction_workflow."):
            expected = expected.replace(prefix + "v15", prefix + "v16")
        if name == "prepare_miners.py":
            expected = expected.replace("[current repair and validation record](../../notes/six-candidate-r13-remediation.md)",
                                        "[current repair and validation record](../../notes/six-candidate-r14-remediation.md)")
        assert (ROOT / name).read_text() == expected, "Unexpected builder change: " + name
    assert (ROOT / "AGENTS.md").read_bytes().startswith(git("show", before["starting_commit"] + ":AGENTS.md"))
    targets = []
    for row in before["targets"]:
        source, artifact = ROOT / row["source"], ROOT / row["artifact"]
        data = source.read_bytes()
        assert 0 < len(data) < 900000
        tree = ast.parse(data.decode("utf-8", errors="strict"))
        policy = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
        policy_sha = sha(ast.dump(policy, include_attributes=False).encode())
        assert policy_sha == row["model_policy_ast_sha256"], "Model policy changed: " + row["source"]
        nodes = definitions(tree)
        for name, digest in row["native_policy_asts"].items():
            assert sha(ast.dump(nodes[name], include_attributes=False).encode()) == digest, ("Native policy changed", row["source"], name)
        suffix = ".v16" if source.name == "alternate.py" else ".v18"
        assert identity(tree) == row["identity"].rsplit(".", 1)[0] + suffix
        if args.stage == "final":
            assert data == artifact.read_bytes(), "Generated source mismatch: " + row["artifact"]
        targets.append({"source": row["source"], "artifact": row["artifact"], "identity": identity(tree),
                        "bytes": len(data), "sha256": sha(data), "model_policy_ast_sha256": policy_sha})
    public = ROOT.parents[1] / "public/oro"
    assert git("rev-parse", "HEAD", cwd=public).decode().strip() == before["public_reference"]
    assert not git("status", "--porcelain", cwd=public).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    result = {"starting_commit": before["starting_commit"], "head": git("rev-parse", "HEAD").decode().strip(),
              "stage": args.stage, "original_files_checked": len(before["original_files"]),
              "authorized_original_changes": sorted(changed), "model_policy_asts_unchanged": True,
              "native_policy_asts_unchanged": True,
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
