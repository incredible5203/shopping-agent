"""Reproduce the v23 space savings and restore the removed local annotations in memory."""
import ast
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

fork = Path("forks/fork_2")
review = fork / "analysis/v23-review"
prior = (fork / "agent_v23.py").read_bytes()
now = Path(sys.argv[1]).read_bytes()
lib = runpy.run_path(str(review / "size_trials.py"))
deleted, cuts = runpy.run_path(str(review / "deletion_trial.py"))["arm"](prior)
shared, edits = lib["shared"](deleted)
assert sha256(shared).hexdigest() == "85b08e22ace9a3ae17a2a2a0c7b696549407af6433af164cdafa7392609fe5b7"

# Match local, single-line empty list/dict assignments only. Class fields and signatures stay typed.
lines = shared.splitlines(keepends=True)
bare = lines.copy()
sites = set()
for fn in ast.walk(ast.parse(shared)):
    if not isinstance(fn, ast.FunctionDef):
        continue
    pending = list(fn.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            continue
        pending.extend(ast.iter_child_nodes(node))
        if not (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
                and isinstance(node.value, (ast.Dict, ast.List)) and node.lineno == node.end_lineno):
            continue
        if getattr(node.value, "keys", None) or getattr(node.value, "elts", None):
            continue
        i = node.lineno - 1
        bare[i] = lines[i][:node.target.end_col_offset] + lines[i][node.annotation.end_col_offset:]
        sites.add(i)

actual = now.splitlines(keepends=True)
restored = actual.copy()
count = 0
for old, new, length in SequenceMatcher(None, bare, actual, autojunk=False).get_matching_blocks():
    for i in range(old, old + length):
        if i in sites:
            restored[new + i - old] = lines[i]
            count += 1
typed = b"".join(restored)
shape = lib["code_shape"]
assert shape(compile(typed, "agent.py", "exec", dont_inherit=True)) == shape(lib["check_bytes"](now))
print(json.dumps(dict(source=sha256(now).hexdigest(), baseline=len(prior), deleted=len(prior)-len(deleted),
                      reuse=len(deleted)-len(shared), reduced_base=len(shared), locals=count,
                      local_savings=len(typed)-len(now), same_code_with_local_types=True,
                      net_functional_bytes=len(typed)-len(shared), final=len(now),
                      saved=len(prior)-len(now), remaining=899999-len(now)), indent=2))
