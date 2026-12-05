"""Bind SINGLE policy gate inputs; preserve every historical record."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMMON = "d90ceede6513bab0a37c72b6f77636b3f3343eef"
paths = ["implementations/single_precision/agent.py", "implementations/single_precision/alternate.py"]
paths += [str(path.relative_to(ROOT)) for path in sorted((ROOT / "tests").glob("test_single*.py"))]
paths += ["tests/test_specialist_candidate_parity.py", "tests/test_independent_family_contracts.py", "tests/test_r3_recorded_tf6.py", "tests/r3_tf6_world.py", "tests/round4_cart_world.py"]
paths += [str(path.relative_to(ROOT)) for path in sorted(HERE.glob("*.py"))]
rows = []
for path in paths:
    raw = (ROOT / path).read_bytes()
    ast.parse(raw)
    rows.append({"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
policy = []
for path in paths[:2]:
    def model(tree):
        return ast.dump(next(n for n in ast.parse(tree).body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"), include_attributes=False)
    before = subprocess.check_output(["git", "show", COMMON+":"+path], cwd=ROOT)
    assert model(before) == model((ROOT / path).read_bytes())
    policy.append({"path": path, "unchanged": True})
output = HERE / sys.argv[1]
assert not output.exists(), output
output.write_text(json.dumps({"common_source_checkpoint": COMMON, "paths": rows, "policy_ast": policy}, indent=2)+"\n")
print("Bound", len(rows), "SINGLE source-gate inputs; model policy AST unchanged")
