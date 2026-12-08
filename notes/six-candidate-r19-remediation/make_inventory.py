"""Write the immutable R19 freeze inventory from committed Git objects.

Adapted from the R18 make_inventory.py. The inventory is taken at the R19
freeze commit (plan section 5, step 1: acceptance, tooling and baseline frozen
before any R19 source edit), not at HEAD, so it does not depend on the working
tree or on later commits.

- Every tracked file is bound by mode, Git blob and byte count.
- The X targets (X0, X1) bind identity, bytes, SHA-256, the model-policy AST
  and the protected native optional-method ASTs carried through R18 unchanged.
- X2 is planned (plan section 7) and has no bytes at the freeze.
- The frozen S and M engines (S0, S1, M0, M1) bind their source and artifact
  bytes, SHA-256 and identities, and the last commit that wrote each file at
  or before the freeze (its R18 head). They receive no R19 package or build.
- The frozen acceptance fixtures are listed: the R18 frozen set, the earlier
  frozen live harnesses and the R19 freeze's own test files.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FREEZE_COMMIT = "ec5f22e01642c1d2a6a3e4d7f11117f88e6e8ae6"
# The protected native optional methods exactly as the R18 inventory listed them for the X family.
NATIVE = {
    "implementations/mixed_adaptive/agent.py": ["LivePlan.schedule_observed_question"],
    "implementations/mixed_adaptive/alternate.py": ["TransactionWorkflow.progress", "TransactionWorkflow.choose_action"],
}
X_TARGETS = {
    "X0": ("implementations/mixed_adaptive/agent.py", "miners/03_mixed_adaptive/agent.py"),
    "X1": ("implementations/mixed_adaptive/alternate.py", "miners/03_mixed_adaptive/agent_v1.py"),
}
X_PLANNED = {
    "X2": ("implementations/mixed_adaptive/x2.py", "miners/03_mixed_adaptive/agent_v2.py"),
}
FROZEN_ENGINES = {
    "S0": ("implementations/single_precision/agent.py", "miners/01_single_precision/agent.py"),
    "S1": ("implementations/single_precision/alternate.py", "miners/01_single_precision/agent_v1.py"),
    "M0": ("implementations/multi_optimizer/agent.py", "miners/02_multi_optimizer/agent.py"),
    "M1": ("implementations/multi_optimizer/alternate.py", "miners/02_multi_optimizer/agent_v1.py"),
}
EARLIER_FROZEN = ["tests/r16_live_worlds.py", "tests/r16_live_data.json", "tests/r17_live_worlds.py"]
R18_ACCEPTANCE = "notes/six-candidate-r18-remediation/preimplementation-acceptance.json"


def git(*args, cwd=ROOT):
    # The public reference checkout has a different owner; scope the exception
    # to this read-only invocation instead of changing global Git configuration.
    return subprocess.check_output(["git", "-c", "safe.directory=" + str(cwd), "-C", str(cwd), *args])


def definitions(tree, prefix=""):
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            result[prefix + node.name] = node
            if isinstance(node, ast.ClassDef):
                result.update(definitions(node, prefix + node.name + "."))
    return result


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ast_sha(node):
    return sha(ast.dump(node, include_attributes=False).encode())


def identity(data):
    tree = ast.parse(data.decode("utf-8", errors="strict"))
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))


def head_commit(commit, path):
    return git("log", "-1", "--format=%H", commit, "--", path).decode().strip()


def main():
    commit = git("rev-parse", "--verify", FREEZE_COMMIT + "^{commit}").decode().strip()
    assert commit == FREEZE_COMMIT
    files = []
    for line in git("ls-tree", "-r", "-l", "--full-tree", commit).decode().splitlines():
        meta, path = line.split("\t", 1)
        mode, kind, blob, size = meta.split()
        assert kind == "blob"
        files.append({"path": path, "mode": mode, "git_blob": blob, "bytes": int(size)})
    tracked = {row["path"] for row in files}
    x_targets = []
    for slot, (source, artifact) in X_TARGETS.items():
        data = git("show", commit + ":" + source)
        built = git("show", commit + ":" + artifact)
        tree = ast.parse(data.decode("utf-8", errors="strict"))
        nodes = definitions(tree)
        policies = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"]
        assert len(policies) == 1, source
        x_targets.append({
            "slot": slot, "source": source, "artifact": artifact, "identity": identity(data),
            "bytes": len(data), "sha256": sha(data), "source_head_commit": head_commit(commit, source),
            "artifact_identity": identity(built), "artifact_bytes": len(built), "artifact_sha256": sha(built),
            "artifact_head_commit": head_commit(commit, artifact), "source_equals_artifact": data == built,
            "model_policy_ast_sha256": ast_sha(nodes["InferenceModelPolicy"]),
            "native_policy_asts": {name: ast_sha(nodes[name]) for name in NATIVE[source]},
        })
    x_planned = []
    for slot, (source, artifact) in X_PLANNED.items():
        assert source not in tracked and artifact not in tracked, slot
        x_planned.append({"slot": slot, "source": source, "artifact": artifact, "exists_at_freeze": False})
    frozen = []
    for slot, (source, artifact) in FROZEN_ENGINES.items():
        data = git("show", commit + ":" + source)
        built = git("show", commit + ":" + artifact)
        frozen.append({
            "slot": slot, "source": source, "source_identity": identity(data), "source_bytes": len(data),
            "source_sha256": sha(data), "source_r18_head_commit": head_commit(commit, source),
            "artifact": artifact, "artifact_identity": identity(built), "artifact_bytes": len(built),
            "artifact_sha256": sha(built), "artifact_r18_head_commit": head_commit(commit, artifact),
        })
    r18_frozen = [row["path"] for row in json.loads(git("show", commit + ":" + R18_ACCEPTANCE))["fixtures"]]
    r19_frozen = sorted(line for line in git("show", "--name-only", "--diff-filter=A", "--format=", commit).decode().splitlines()
                        if line.startswith("tests/"))
    for path in r18_frozen + EARLIER_FROZEN + r19_frozen:
        assert path in tracked, path
    public = ROOT.parents[1] / "public/oro"
    record = {
        "freeze_commit": commit,
        "branch": git("branch", "--show-current").decode().strip(),
        "original_files": files,
        "x_targets": x_targets,
        "x_planned": x_planned,
        "frozen_engines": frozen,
        "frozen_fixtures": {"r18": r18_frozen, "earlier": EARLIER_FROZEN, "r19_freeze": r19_frozen},
        "public_reference": git("rev-parse", "HEAD", cwd=public).decode().strip(),
        "public_reference_clean": not git("status", "--porcelain", cwd=public).strip(),
        "scope": ("Immutable R19 freeze inventory (X family). Every original tracked file at the freeze commit is "
                  "protected except the authorised changes checkpoint.py verifies: the X sources and their built "
                  "artifacts and manifests, the builders, append-only records, and tests changed only through the "
                  "R19 registries replayed from their witness commits. S0, S1, M0 and M1 are frozen: their "
                  "sources and artifacts stay byte-identical to the R18 heads recorded here."),
    }
    out = HERE / "before.json"
    with out.open("x") as handle:
        json.dump(record, handle, indent=1)
        handle.write("\n")
    print(json.dumps({"freeze_commit": commit, "files": len(files), "x_targets": [t["identity"] for t in x_targets],
                      "frozen_engines": {t["slot"]: t["source_identity"] for t in frozen}}))


if __name__ == "__main__":
    main()
