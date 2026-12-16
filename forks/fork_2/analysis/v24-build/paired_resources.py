"""Compare v23 and v24 on the same nine scripted timelines and price inputs."""
import json
from pathlib import Path
import runpy
import sys

source = Path(sys.argv[1]).resolve()
control = Path("forks/fork_2/agent_v23.py").resolve()
lib = runpy.run_path("forks/fork_2/analysis/v23-build/resources.py")
digest = lib["digest"]
pin = digest(source)
assert digest(control) == "3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9"
measure = lib["resources"]
# Keep the original seed and timeline. Change only the first agent in the paired run.
measure.__globals__["source22"] = control
results = {}
for key, data in measure(source):
    results[key] = dict(v23=data["v22"], v24=data["v23"], delta=data["delta"], ok=data["ok"])
assert pin == digest(source)
print(json.dumps(dict(v23=digest(control), v24=pin, cases=results), indent=2))
assert len(results) == 9 and all(r["ok"] for r in results.values())
