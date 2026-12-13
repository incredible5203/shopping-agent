import ast, difflib, sys
sys.path.insert(0, '.')
SRC, FORK, OUT = sys.argv[1:4]
def strip_doc(node):
    b = node.body
    if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], 'value', None), ast.Constant) and isinstance(b[0].value.value, str):
        node.body = b[1:] or [ast.Pass()]
def collect(path):
    t = ast.parse(open(path).read()); f = {}; c = {}
    for n in t.body:
        if isinstance(n, ast.FunctionDef):
            strip_doc(n); f[n.name] = ast.unparse(n)
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef):
                    strip_doc(m); f[n.name + '.' + m.name] = ast.unparse(m)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            tg = n.targets if isinstance(n, ast.Assign) else [n.target]
            for x in tg:
                c[ast.unparse(x)] = ast.unparse(n.value) if n.value is not None else ''
    return f, c
sf, sc = collect(SRC); ff, fc = collect(FORK)
with open(OUT, 'w') as o:
    for q in sorted(set(sf) | set(ff)):
        a = sf.get(q); b = ff.get(q)
        if a == b: continue
        o.write('=' * 20 + ' ' + q + (' ADDED' if a is None else ' REMOVED' if b is None else ' CHANGED') + '\n')
        if a is None: o.write(b + '\n'); continue
        if b is None: o.write(a + '\n'); continue
        for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=1):
            o.write(l + '\n')
    for k in sorted(set(sc) | set(fc)):
        a = sc.get(k); b = fc.get(k)
        if a == b: continue
        o.write('=' * 20 + ' CONST ' + k + '\n')
        if a is None: o.write(b + '\n'); continue
        try:
            av = ast.literal_eval(a); bv = ast.literal_eval(b)
            if isinstance(av, str) and isinstance(bv, str):
                for l in difflib.unified_diff(av.split('\n'), bv.split('\n'), lineterm='', n=0):
                    o.write(l + '\n')
                continue
        except Exception:
            pass
        o.write('- ' + a + '\n+ ' + b + '\n')
