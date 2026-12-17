"""Remove the reversible space savings from the review diff. Optional second argument writes that diff."""
import ast
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "reserve-Codex.py"))
FORK = HERE.parents[1]
ALLOW = {"_EnvLane.call", "Runtime.start_counts", "Runtime.think", "Runtime.act", "Request._state",
         "Interview.note_reply", "Loom.context", "Loom.call_reply"}
NEW = {"Loom.gap_state", "Loom.compare_gap"}


def methods(text):
    tree = ast.parse(text)
    result = {}
    for entry in tree.body:
        if isinstance(entry, ast.ClassDef):
            for method in entry.body:
                if isinstance(method, ast.FunctionDef):
                    key = entry.name + "." + method.name
                    assert key not in result, key
                    result[key] = ast.dump(method)
            entry.body = [node for node in entry.body if not isinstance(node, ast.FunctionDef)]
    return result, tree


def report(source, patch=None):
    raw = (FORK / "agent_v25.py").read_bytes()
    assert sha256(raw).hexdigest() == R["PIN"]
    log = R["MATRIX"]["clean"](raw.decode())
    lookup = R["SPACE"]["candidate"](log)
    clean = R["candidate"](lookup)
    for step, text in [("space", lookup), ("reserve", clean)]:
        expected = json.loads((HERE / (step + "-Codex.json")).read_bytes())
        assert sha256(text.encode()).hexdigest() == expected["sha256"]
    tested = source.read_bytes()
    assert tested == (FORK / "dist/agent.py").read_bytes()
    left, before = methods(clean)
    right, after = methods(tested.decode())
    changed = {k for k in left.keys() & right.keys() if left[k] != right[k]}
    assert changed == ALLOW and not left.keys()-right.keys() and right.keys()-left.keys() == NEW, changed
    added, = [node for node in after.body if isinstance(node, ast.Import) and ast.unparse(node) == "import copy"]
    after.body.remove(added)
    assert ast.dump(before) == ast.dump(after)
    diff = "".join(unified_diff(clean.splitlines(True), tested.decode().splitlines(True),
                                fromfile="v25-after-cleanup.py", tofile="agent.py", n=3))
    if patch:
        patch.write_text(diff)
    return dict(base=R["PIN"], candidate=sha256(tested).hexdigest(), bytes=len(tested), identical_dist=True,
                logging_saved=len(raw)-len(log.encode()), lookup_saved=len(log.encode())-len(lookup.encode()),
                record_saved=len(lookup.encode())-len(clean.encode()), behavior_added=len(tested)-len(clean.encode()),
                imported=["copy"], changed=sorted(changed), new=sorted(NEW),
                unchanged_methods=len(left)-len(changed), remaining_module_identical=True,
                diff_sha256=sha256(diff.encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(report(*map(Path, sys.argv[1:])), indent=2))
