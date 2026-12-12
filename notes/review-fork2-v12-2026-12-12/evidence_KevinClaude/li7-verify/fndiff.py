import ast, sys
def funcs(path):
    src = open(path).read()
    tree = ast.parse(src)
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef,)):
                    out[f'{node.name}.{f.name}'] = (ast.dump(f), f.lineno, f.end_lineno)
    for f in tree.body:
        if isinstance(f, ast.FunctionDef):
            out[f.name] = (ast.dump(f), f.lineno, f.end_lineno)
    return out
a = funcs(sys.argv[1]); b = funcs(sys.argv[2])
names = sys.argv[3:] 
for n in names:
    ka = [k for k in a if k.endswith('.' + n) or k == n]
    kb = [k for k in b if k.endswith('.' + n) or k == n]
    for k in sorted(set(ka) | set(kb)):
        x, y = a.get(k), b.get(k)
        st = 'missing-in-src' if x is None else 'missing-in-v12' if y is None else ('same' if x[0] == y[0] else 'DIFFER')
        print(f'{k:40s} {st:16s} src:{x[1] if x else "-"}-{x[2] if x else "-"} v12:{y[1] if y else "-"}-{y[2] if y else "-"}')
