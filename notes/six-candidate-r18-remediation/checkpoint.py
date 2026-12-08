"""Verify R15 input preservation, approved transforms, policies and native deltas.

Adapted from the R17 checkpoint for R18. Each family advances from its own
reviewed identity to the version in identities.json; the frozen R18 acceptance fixtures are authenticated; a protected
native optional-method AST may differ only when `native-method-deltas.json`
records that exact method with a reason, and its current hash is reported.
An independently adjudicated frozen-fixture correction is verified as the
frozen Git witness plus only its transform in `frozen-fixture-transforms.json`;
R15-authored non-frozen tests changed later are verified against
`post-freeze-test-revisions.json`.
The public reference checkout has a different owner, so its read-only Git
calls scope `safe.directory` to that invocation.
"""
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
# Per-family final identities: each target advances from its own before.json
# identity to the version recorded in identities.json.
FINAL_IDENTITIES = json.loads((HERE / "identities.json").read_text())["final"]


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-c", "safe.directory=" + str(cwd), "-C", str(cwd), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def transform(text, row):
    if row.get("function"):
        node = next(n for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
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
    deltas = json.loads((HERE / "native-method-deltas.json").read_text())
    assert migrations["starting_commit"] == before["starting_commit"] == deltas["starting_commit"]
    prospective = json.loads((HERE / "preimplementation-acceptance.json").read_text())
    # An adjudicated frozen-fixture correction is verified as the exact frozen
    # Git witness plus only its recorded transform; everything else is byte-exact.
    corrections = json.loads((HERE / "frozen-fixture-transforms.json").read_text())
    corrected = {row["path"] for row in corrections["transforms"]}
    for row in prospective["fixtures"]:
        path = ROOT / row["path"]
        frozen = git("show", corrections["freeze_commit"] + ":" + row["path"])
        assert len(frozen) == row["bytes"] and sha(frozen) == row["sha256"], "Frozen witness mismatch: " + row["path"]
        if row["path"] in corrected:
            expected = frozen.decode()
            for change in corrections["transforms"]:
                if change["path"] == row["path"]:
                    expected = transform(expected, change)
            assert path.read_text() == expected, "Unauthorized frozen fixture change: " + row["path"]
        else:
            assert path.stat().st_size == row["bytes"] and sha(path.read_bytes()) == row["sha256"], "Frozen acceptance changed: " + row["path"]
    assert corrected <= {row["path"] for row in prospective["fixtures"]}
    # R15-authored non-frozen test files changed after their first commit must
    # equal their recorded witness plus only the recorded revisions.
    revisions = json.loads((HERE / "post-freeze-test-revisions.json").read_text())["revisions"]
    for name in {row["path"] for row in revisions}:
        rows = [row for row in revisions if row["path"] == name]
        assert len({row["witness_commit"] for row in rows}) == 1, name
        expected = git("show", rows[0]["witness_commit"] + ":" + name).decode()
        for row in rows:
            expected = transform(expected, row)
        assert (ROOT / name).read_text() == expected, "Unrecorded post-freeze test change: " + name
    allowed = ALLOWED | {row["path"] for row in migrations["transforms"]}
    changed, other_operator = [], []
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
            if row["path"] not in allowed:
                # Another operator commits in this checkout. An original outside the
                # task paths may differ only through their committed changes: the file
                # equals HEAD and no commit by this task's author touched it.
                authors = set(git("log", "--format=%an", before["starting_commit"] + "..HEAD", "--", row["path"]).decode().split("\n")) - {""}
                assert authors and "iTopTech" not in authors, "Protected original changed: " + row["path"]
                assert not git("status", "--porcelain", "--", row["path"]).strip(), "Uncommitted protected change: " + row["path"]
                other_operator.append({"path": row["path"], "authors": sorted(authors)})
                continue
            changed.append(row["path"])
    for name in {row["path"] for row in migrations["transforms"]}:
        expected = git("show", before["starting_commit"] + ":" + name).decode()
        for row in migrations["transforms"]:
            if row["path"] == name:
                expected = transform(expected, row)
        assert (ROOT / name).read_text() == expected, "Unauthorized test change: " + name
    for name in ("prepare_miners.py", "prepare_six_miners.py"):
        expected = git("show", before["starting_commit"] + ":" + name).decode()
        for row in before["targets"]:
            family = Path(row["source"]).parent.name
            kind = "alternate" if row["source"].endswith("alternate.py") else "primary"
            expected = expected.replace(row["identity"], row["identity"].rsplit(".", 1)[0] + "." + FINAL_IDENTITIES[family][kind])
        if name == "prepare_miners.py":
            expected = expected.replace("[current repair and validation record](../../notes/six-candidate-r17-remediation.md)",
                                        "[current repair and validation record](../../notes/six-candidate-r18-remediation.md)")
        assert (ROOT / name).read_text() == expected, "Unexpected builder change: " + name
    assert (ROOT / "AGENTS.md").read_bytes().startswith(git("show", before["starting_commit"] + ":AGENTS.md"))
    recorded = {(row["source"], row["method"]): row for row in deltas["deltas"]}
    model_policy = json.loads((HERE / "model-policy-deltas.json").read_text())
    targets, native_changed, policy_changed = [], [], []
    for row in before["targets"]:
        source, artifact = ROOT / row["source"], ROOT / row["artifact"]
        data = source.read_bytes()
        assert 0 < len(data) < 900000
        tree = ast.parse(data.decode("utf-8", errors="strict"))
        nodes = definitions(tree)
        policy_sha = sha(ast.dump(nodes["InferenceModelPolicy"], include_attributes=False).encode())
        if policy_sha != row["model_policy_ast_sha256"]:
            # R18 section 5: the user decided Haiku-first routing with a bounded
            # Sonnet fallback and a per-run spend guard. Only the listed sources may
            # change their policy AST, and every change is reported.
            assert row["source"] in model_policy["authorized_sources"], "Model policy changed: " + row["source"]
            policy_changed.append({"source": row["source"], "before": row["model_policy_ast_sha256"], "current": policy_sha})
        for name, digest in row["native_policy_asts"].items():
            current = sha(ast.dump(nodes[name], include_attributes=False).encode())
            if current != digest:
                assert (row["source"], name) in recorded, ("Unrecorded native policy change", row["source"], name)
                native_changed.append({"source": row["source"], "method": name, "before": digest, "current": current,
                                       "reason": recorded[(row["source"], name)]["reason"]})
        final = FINAL_IDENTITIES[source.parent.name]["alternate" if source.name == "alternate.py" else "primary"]
        assert identity(tree) == row["identity"].rsplit(".", 1)[0] + "." + final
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
              "authorized_original_changes": sorted(changed),
              "other_operator_committed_changes": other_operator,
              "adjudicated_frozen_fixture_corrections": sorted(corrected),
              "post_freeze_test_revisions": sorted({row["path"] for row in revisions}), "model_policy_asts_unchanged_except_authorized": True,
              "authorized_model_policy_changes": policy_changed,
              "native_policy_asts_unchanged_except_recorded": True, "recorded_native_method_deltas": native_changed,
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
