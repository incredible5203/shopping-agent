"""Remove only empty collection annotations from instance assignments inside methods."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

source, output = map(Path, sys.argv[1:])
raw = source.read_bytes()
lib = runpy.run_path("forks/fork_2/analysis/v23-review/size_trials.py")
shape, check = lib["code_shape"], lib["check_bytes"]
lines = raw.splitlines(keepends=True)
changes = set()
for fn in ast.walk(ast.parse(raw)):
    if not isinstance(fn, ast.FunctionDef):
        continue
    for node in fn.body:
        if not (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Attribute)
                and isinstance(node.target.value, ast.Name) and node.target.value.id == 'self'
                and node.lineno == node.end_lineno and node.value is not None
                and ast.unparse(node.value) in ("[]", "{}", "set()")):
            continue
        i = node.lineno - 1
        a, b = node.target.end_col_offset, node.annotation.end_col_offset
        assert lines[i][a:b].startswith(b": ")
        lines[i] = lines[i][:a] + lines[i][b:]
        changes.add(i)
new = b"".join(lines)
assert shape(check(new)) == shape(check(raw))
assert source.read_bytes() == raw
with output.open("xb") as f:
    f.write(new)
print(json.dumps(dict(source=sha256(raw).hexdigest(), sha256=sha256(new).hexdigest(),
                      bytes=len(new), saved=len(raw)-len(new), removed=len(changes),
                      code_equal=True, room=899999-len(new)), indent=2))
