"""Reproduce the independent tests from private/oro. Arguments are the v24 development and frozen paths."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

here = Path(__file__).parent
before, after = map(Path, sys.argv[1:])
control = "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
pin = "21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51"


def verify():
    assert sha256(before.read_bytes()).hexdigest() == control
    assert sha256(after.read_bytes()).hexdigest() == pin


def run(test, path, *args):
    return json.loads(subprocess.check_output([sys.executable, "-IB", here / (test + ".py"), path, *args]))


verify()
summary = dict(control=control, frozen=pin)
for test in ("scope_independent", "language_scope"):
    row = run(test, after, "--control", before, "--check")
    assert not row["lost"] and not row["new_wrong"]
    summary[test] = {k: v for k, v in row.items() if k not in ("changed", "changes", "control", "sha256")}
    summary[test]["changed_cases"] = len(row.get("changed", row.get("changes", {})))
assert not summary["scope_independent"]["failures"]
assert summary["language_scope"]["changed_cases"] == 0
for test in ("scope_matrix", "brief_paths", "order_matrix", "final_owners"):
    pair = {}
    for key, path in (("control", before), ("frozen", after)):
        args = ["--check"] if key == "frozen" and test != "final_owners" else []
        row = run(test, path, *args)
        if test == "final_owners":
            row = dict(cases=len(row["cases"]), failures=row["failures"])
        else:
            row.pop("source", None)
        pair[key] = row.get("results", row)
    summary[test] = pair
assert not summary["final_owners"]["frozen"]["failures"]
assert summary["brief_paths"]["control"]["sparse"] == summary["brief_paths"]["frozen"]["sparse"]
a, b = [run("approval_regression", path, "--preflight") for path in (before, after)]
assert a.pop("source") == control and b.pop("source") == pin and a == b
summary["approval"] = {name: {k: v for k, v in row.items() if k != "rows"} for name, row in b.items()}
summary["held_cart"] = run("held_check", after)
verify()
print(json.dumps(summary, indent=2))
