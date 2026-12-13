"""Unified diff (AST-unparsed, docstrings stripped) of named functions: source vs fork version."""
import ast, difflib, sys
SRC, FORK = sys.argv[1], sys.argv[2]
names = sys.argv[3].split(',')
def collect(path):
    tree = ast.parse(open(path).read()); out = {}
    for n in tree.body:
        if isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef):
                    out[m.name] = (ast.unparse(m), m.lineno)
        elif isinstance(n, ast.FunctionDef):
            out[n.name] = (ast.unparse(n), n.lineno)
    return out
s, f = collect(SRC), collect(FORK)
for nm in names:
    a, b = s.get(nm), f.get(nm)
    print('=' * 30, nm, 'src line', a and a[1], 'fork line', b and b[1])
    if a is None:
        print('(fork only)'); print(b[0] if b else '(absent)'); continue
    if b is None:
        print('(source only)'); continue
    for line in difflib.unified_diff(a[0].splitlines(), b[0].splitlines(), 'source', 'fork', lineterm='', n=1):
        print(line)
