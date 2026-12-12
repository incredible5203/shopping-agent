import ast, sys, hashlib
def funcs(path):
    src = open(path).read()
    tree = ast.parse(src)
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.setdefault(node.name, []).append(ast.dump(node, include_attributes=False))
    return out
names = sys.argv[1].split(',')
paths = sys.argv[2:]
fs = [funcs(p) for p in paths]
for n in names:
    hs = []
    for f in fs:
        v = f.get(n)
        hs.append(hashlib.sha1('\n'.join(v).encode()).hexdigest()[:8] if v else '-')
    print(f'{n:22s}', ' '.join(hs))
