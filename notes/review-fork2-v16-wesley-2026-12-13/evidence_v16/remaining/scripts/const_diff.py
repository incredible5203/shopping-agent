"""Sentence-level diff of named module constants (source vs fork), read as text via ast (no import)."""
import ast, difflib, re, sys
SRC, FORK = sys.argv[1], sys.argv[2]
names = sys.argv[3].split(',')
def consts(path):
    out = {}
    for n in ast.parse(open(path).read()).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            try:
                out[n.targets[0].id] = ast.literal_eval(n.value)
            except Exception:
                out[n.targets[0].id] = ast.unparse(n.value)
    return out
s, f = consts(SRC), consts(FORK)
for nm in names:
    a, b = s.get(nm), f.get(nm)
    print('=' * 20, nm, 'source' if a is not None else '(not in source)', 'fork' if b is not None else '(not in fork)')
    split = lambda t: [x for x in re.split(r'(?<=[.!?])\s+|\n', str(t or '')) if x.strip()]
    for line in difflib.unified_diff(split(a), split(b), 'source', 'fork', lineterm='', n=0):
        print(line)
