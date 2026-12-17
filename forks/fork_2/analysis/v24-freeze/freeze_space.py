"""Measure optional local annotation removal on an isolated source and compare nested code."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

source, output = map(Path, sys.argv[1:])
assert source.resolve() != output.resolve()
raw = source.read_bytes()
lib = runpy.run_path("forks/fork_2/analysis/v23-review/size_trials.py")
shape, check = lib["code_shape"], lib["check_bytes"]
tree = ast.parse(raw)
lines = raw.splitlines(keepends=True)
changes = {}
for fn in ast.walk(tree):
    if not isinstance(fn, ast.FunctionDef):
        continue
    stack = list(fn.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        stack.extend(ast.iter_child_nodes(node))
        if not (isinstance(node, ast.AnnAssign) and node.value is not None
                and node.lineno == node.end_lineno and isinstance(node.target, ast.Name)):
            continue
        i = node.lineno - 1
        assert i not in changes
        a, b = node.target.end_col_offset, node.annotation.end_col_offset
        assert lines[i][a:b].startswith(b": ")
        lines[i] = lines[i][:a] + lines[i][b:]
        changes[i] = fn.name
new = b"".join(lines)
assert shape(check(new)) == shape(check(raw))
assert source.read_bytes() == raw
with output.open("xb") as f:
    f.write(new)
print(json.dumps(dict(source=sha256(raw).hexdigest(), sha256=sha256(new).hexdigest(),
                      bytes=len(new), saved=len(raw)-len(new), removed=len(changes),
                      code_equal=True, room=899999-len(new)), indent=2))
