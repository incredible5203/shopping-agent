"""Write the immutable R16 starting inventory from committed Git objects.

Every tracked file is bound by mode, Git blob and byte count at the starting
commit. The six targets bind identity, bytes, SHA-256, the model-policy AST and
the seventeen protected native optional-method ASTs carried through R15 (S1 optional_question at its R15-recorded AST).
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVE = {
    "implementations/single_precision/agent.py": ["VerificationFSM.interpret_listing", "VerificationFSM.profile_store", "VerificationFSM.relation_checks"],
    "implementations/single_precision/alternate.py": ["PrecisionProofs.plan", "PrecisionProofs.optional_question", "PrecisionProofs.decisive_question", "PrecisionProofs.proof_outcomes", "PrecisionProofs.cart_work"],
    "implementations/multi_optimizer/agent.py": ["CandidateTable.acquisition_priority", "CandidateTable.competitive", "CandidateTable.bounded_baskets", "OptimizerEpisode.ordered_proof_priority"],
    "implementations/multi_optimizer/alternate.py": ["FrontierLedger.support_domains", "FrontierLedger.frontier"],
    "implementations/mixed_adaptive/agent.py": ["LivePlan.schedule_observed_question"],
    "implementations/mixed_adaptive/alternate.py": ["TransactionWorkflow.progress", "TransactionWorkflow.choose_action"],
}
ARTIFACT = {
    "implementations/single_precision/agent.py": "miners/01_single_precision/agent.py",
    "implementations/single_precision/alternate.py": "miners/01_single_precision/agent_v1.py",
    "implementations/multi_optimizer/agent.py": "miners/02_multi_optimizer/agent.py",
    "implementations/multi_optimizer/alternate.py": "miners/02_multi_optimizer/agent_v1.py",
    "implementations/mixed_adaptive/agent.py": "miners/03_mixed_adaptive/agent.py",
    "implementations/mixed_adaptive/alternate.py": "miners/03_mixed_adaptive/agent_v1.py",
}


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


def main():
    commit = git("rev-parse", "HEAD").decode().strip()
    files = []
    for line in git("ls-tree", "-r", "-l", "--full-tree", commit).decode().splitlines():
        meta, path = line.split("\t", 1)
        mode, kind, blob, size = meta.split()
        assert kind == "blob"
        files.append({"path": path, "mode": mode, "git_blob": blob, "bytes": int(size)})
    targets = []
    for source, artifact in ARTIFACT.items():
        data = git("show", commit + ":" + source)
        assert data == git("show", commit + ":" + artifact)
        tree = ast.parse(data.decode("utf-8", errors="strict"))
        nodes = definitions(tree)
        identity = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                        and any(isinstance(t, ast.Name) and t.id == "IMPLEMENTATION_ID" for t in n.targets))
        targets.append({
            "source": source, "artifact": artifact, "identity": identity, "bytes": len(data), "sha256": sha(data),
            "model_policy_ast_sha256": sha(ast.dump(nodes["InferenceModelPolicy"], include_attributes=False).encode()),
            "native_policy_asts": {name: sha(ast.dump(nodes[name], include_attributes=False).encode()) for name in NATIVE[source]},
        })
    public = ROOT.parents[1] / "public/oro"
    record = {
        "starting_commit": commit,
        "branch": git("branch", "--show-current").decode().strip(),
        "original_files": files,
        "targets": targets,
        "public_reference": git("rev-parse", "HEAD", cwd=public).decode().strip(),
        "public_reference_clean": not git("status", "--porcelain", cwd=public).strip(),
        "scope": ("Immutable preimplementation inventory for the authorized R16 update. All original files and "
                  "policies are protected except explicit source/build/generated/test transform allowances and "
                  "individually recorded native-method deltas."),
    }
    out = HERE / "before.json"
    with out.open("x") as handle:
        json.dump(record, handle, indent=1)
        handle.write("\n")
    print(json.dumps({"starting_commit": commit, "files": len(files), "targets": [t["identity"] for t in targets]}))


if __name__ == "__main__":
    main()
