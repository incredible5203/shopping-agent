"""Measure the v24 development and frozen candidates on the same nine scripted timelines."""
import json
from pathlib import Path
import runpy
import sys

source = Path(sys.argv[1]).resolve()
control = Path(sys.argv[2]).resolve()
lib = runpy.run_path("forks/fork_2/analysis/v23-build/resources.py")
digest = lib["digest"]
pin = digest(source)
assert digest(control) == "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
measure = lib["resources"]
# Keep the original seed and timeline. Change only the first agent in the paired run.
measure.__globals__["source22"] = control
results = {}
for key, data in measure(source):
    results[key] = dict(development=data["v22"], candidate=data["v23"], delta=data["delta"], ok=data["ok"])
assert pin == digest(source)
print(json.dumps(dict(development=digest(control), candidate=pin, cases=results), indent=2))
assert len(results) == 9 and all(r["ok"] for r in results.values())
