"""Functions that differ from the source only in decorators, or only in docstrings (v15). Usage: python3 -I -B decor_only.py SRC FORK"""
import ast, sys
def coll(p):
    t = ast.parse(open(p).read()); out = {}
    for n in t.body:
        items = [(n.name + '.' + m.name, m) for m in n.body if isinstance(m, ast.FunctionDef)] if isinstance(n, ast.ClassDef) else [(n.name, n)] if isinstance(n, ast.FunctionDef) else []
        for q, f in items:
            full = ast.unparse(f)
            f2 = ast.parse(full).body[0]
            if f2.body and isinstance(f2.body[0], ast.Expr) and isinstance(getattr(f2.body[0], 'value', None), ast.Constant) and isinstance(f2.body[0].value.value, str):
                f2.body = f2.body[1:] or [ast.Pass()]
            nodoc = ast.unparse(f2)
            f2.decorator_list = []
            bare = ast.unparse(f2)
            out[q] = (full, nodoc, bare)
    return out
s, f = coll(sys.argv[1]), coll(sys.argv[2])
for q in sorted(set(s) & set(f)):
    a, b = s[q], f[q]
    if a[1] != b[1] and a[2] == b[2]:
        print('decorator-only:', q)
    if a[0] != b[0] and a[1] == b[1]:
        print('docstring-only:', q)
