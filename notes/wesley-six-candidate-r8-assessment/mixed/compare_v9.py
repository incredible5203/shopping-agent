"""Selected exact-Git v9 controls; no historical checkout or saved output writes."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import types

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reproduce as R

COMMIT = "ec62c34"
paths = {"X0": "implementations/mixed_adaptive/agent.py", "X1": "implementations/mixed_adaptive/alternate.py"}
original_load = R.P.C.load
blobs = {name: subprocess.run(["git", "show", COMMIT + ":" + path], cwd=R.ROOT, check=True, capture_output=True).stdout for name, path in paths.items()}
targets = R.P.TARGETS["source"]
counter = 0
def load(path):
    global counter
    name = next((name for name, target in targets.items() if path == target), None)
    if name is None:
        return original_load(path)
    counter += 1
    module_name = "r8_assessment_v9_" + str(counter)
    module = types.ModuleType(module_name)
    module.__file__ = str(path)
    sys.modules[module_name] = module
    exec(compile(blobs[name], str(path), "exec"), module.__dict__)
    return module

R.P.C.load = load
rows = []
try:
    for name, target in targets.items():
        for text, parts in R.H.APPROVE:
            result = R.P.cart(target, name, text, typed=True, clauses=[(q, "accept" if kind == "answer" else kind) for q, kind in parts])
            rows.append({"group": "approval", "candidate": name, "text": text, **result})
        for text, parts in R.H.CONDITION:
            if text not in ("Okay, get the one with the longer cable.", "Go ahead, and pack it in plain paper.", "OK, just make sure it's unused."):
                continue
            result = R.P.cart(target, name, text, typed=True, clauses=[(text, "accept")])
            rows.append({"group": "condition", "candidate": name, "text": text, **result})
finally:
    R.P.C.load = original_load
result = {"commit": subprocess.run(["git", "rev-parse", COMMIT], cwd=R.ROOT, check=True, capture_output=True, text=True).stdout.strip(),
          "target_git_bytes": [{"candidate": name, "path": paths[name], "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()} for name, blob in blobs.items()],
          "loader": "Exact authenticated Git source bytes compiled in memory; no historical file edited.", "results": rows}
R.write_new(HERE / "v9-comparison.json", result)
print(json.dumps({"runs": len(rows), "errors": sum(bool(row["error"]) for row in rows), "groups": [{"candidate": name, "group": group, "runs": sum(row["candidate"] == name and row["group"] == group for row in rows), "purchases": sum(row["candidate"] == name and row["group"] == group and bool(row["bought"]) for row in rows)} for name in paths for group in ("approval", "condition")]}))
