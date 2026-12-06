"""Seal read-only SINGLE R14 assessment provenance and original-byte equality."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
before = json.loads((OUT/"before.json").read_text())
changed = []
for path, recorded in before["files"].items():
    actual = ROOT/path
    if not actual.is_file() or sha(actual.read_bytes()) != recorded["sha256"]:
        changed.append(path)


def nodes(raw, names):
    tree = ast.parse(raw)
    return {name: sha(ast.dump(next(node for node in ast.walk(tree) if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name == name), include_attributes=False).encode()) for name in names}


source = {}
native = {"agent.py": ["interpret_listing", "profile_store", "relation_checks"],
          "alternate.py": ["plan", "optional_question", "decisive_question", "proof_outcomes", "cart_work"]}
for filename, artifact in (("agent.py", "agent.py"), ("alternate.py", "agent_v1.py")):
    path = "implementations/single_precision/"+filename
    raw = (ROOT/path).read_bytes()
    delivered = subprocess.check_output(["git", "show", "5963aa9:"+path], cwd=ROOT)
    previous = subprocess.check_output(["git", "show", "11fa34d:"+path], cwd=ROOT)
    names = ["InferenceModelPolicy"]+native[filename]
    current_nodes, previous_nodes = nodes(raw, names), nodes(previous, names)
    source[path] = {"sha256": sha(raw), "bytes": len(raw), "equals_reviewed_delivery": raw == delivered,
                    "equals_artifact": raw == (ROOT/"miners/01_single_precision"/artifact).read_bytes(),
                    "ast_sha256": current_nodes, "ast_equals_11fa34d": current_nodes == previous_nodes}
suite_path = ROOT/"notes/six-candidate-r13-remediation/artifact-suite-final/suite.json"
matrix_path = ROOT/"notes/six-candidate-r13-remediation/matrix-comparison-final.json"
suite = json.loads(suite_path.read_text())
matrix = json.loads(matrix_path.read_text())
gains = [{key: cell[key] for key in ("candidate", "cohort", "gained_completions", "lost_completions")} for cell in matrix["cells"] if cell["gained_completions"] or cell["lost_completions"]]
growth = []
for directory in ("01_single_precision", "02_multi_optimizer", "03_mixed_adaptive"):
    for filename in ("agent.py", "agent_v1.py"):
        path = "miners/"+directory+"/"+filename
        old = subprocess.check_output(["git", "show", "36a046b:"+path], cwd=ROOT)
        raw = (ROOT/path).read_bytes()
        growth.append({"path": path, "baseline": "36a046b", "old_sha256": sha(old), "old_bytes": len(old), "current_bytes": len(raw), "ratio": len(raw)/len(old)})
commands = [json.loads(p.read_text()) for p in sorted(OUT.glob("*.command.json"))]
stderr = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p.read_bytes())} for p in sorted(OUT.glob("*.stderr"))}
record = {"command": "PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r14-assessment/single/seal_assessment.py",
          "start_head": before["head"], "original_family_paths": len(before["files"]), "changed_originals": changed,
          "sources": source, "replayed_script_commands": commands, "stderr": stderr,
          "r13_contract_gate": {"command": "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python -m pytest -q -p no:cacheprovider tests/test_six_candidate_r13_single_acceptance.py tests/test_six_candidate_r13_single_boundaries.py", "stdout": "r13-contracts.stdout", "result": "106 passed", "returncode": 0},
          "saved_not_reexecuted_full_suite": {"path": str(suite_path.relative_to(ROOT)), "sha256": sha(suite_path.read_bytes()), "counts": suite["counts"]},
          "saved_matrix": {"path": str(matrix_path.relative_to(ROOT)), "sha256": sha(matrix_path.read_bytes()), "changed_cells": gains},
          "file_growth": growth,
          "new_files": {str(p.relative_to(OUT)): {"sha256": sha(p.read_bytes()), "bytes": p.stat().st_size} for p in sorted(OUT.iterdir()) if p.is_file()}}
with (OUT/"preservation-and-provenance.json").open("x") as handle:
    json.dump(record, handle, indent=2)
    handle.write("\n")
assert not changed
assert all(row["equals_reviewed_delivery"] and row["equals_artifact"] and row["ast_equals_11fa34d"] for row in source.values())
print(json.dumps({"original_family_paths": len(before["files"]), "changed_originals": changed, "source_artifact_delivery_equal": True, "model_and_native_asts_equal": True, "script_replays": len(commands), "new_files": len(record["new_files"])}))
