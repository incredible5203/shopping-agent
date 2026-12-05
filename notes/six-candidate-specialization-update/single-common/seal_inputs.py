"""Bind common SINGLE source-gate inputs without changing historical records."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
paths = ["implementations/single_precision/agent.py", "implementations/single_precision/alternate.py"]
paths += [str(path.relative_to(ROOT)) for path in sorted((ROOT / "tests").glob("test_single*.py"))]
paths += ["tests/test_specialist_candidate_parity.py", "tests/test_independent_family_contracts.py"]
rows = []
for path in paths:
    raw = (ROOT / path).read_bytes()
    ast.parse(raw)
    rows.append({"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
policy = []
for path in paths[:2]:
    def model(tree):
        return ast.dump(next(n for n in ast.parse(tree).body if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy"), include_attributes=False)
    before = subprocess.check_output(["git", "show", "60a8794:" + path], cwd=ROOT)
    same = model(before) == model((ROOT / path).read_bytes())
    assert same
    policy.append({"path": path, "unchanged": same})
output = HERE / sys.argv[1]
assert not output.exists(), output
output.write_text(json.dumps({"input_checkpoint": "60a8794", "paths": rows, "policy_ast": policy}, indent=2) + "\n")
print("Bound", len(rows), "SINGLE source-gate inputs; model policy AST unchanged")
