import ast, difflib, json, sys, hashlib
SRC = sys.argv[1]; FORK = sys.argv[2]; OUT = sys.argv[3]

def strip_doc(node):
    body = getattr(node, 'body', None)
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant) and isinstance(body[0].value.value, str):
        node.body = body[1:] or [ast.Pass()]
    return node

def collect(path):
    text = open(path).read()
    tree = ast.parse(text)
    funcs = {}; consts = {}; lines = {}
    def addf(qual, node):
        strip_doc(node)
        funcs[qual] = ast.unparse(node)
        lines[qual] = node.lineno
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            addf(n.name, n)
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    addf(n.name + '.' + m.name, m)
                elif isinstance(m, (ast.Assign, ast.AnnAssign)):
                    tg = m.targets if isinstance(m, ast.Assign) else [m.target]
                    for t in tg:
                        consts[n.name + '.' + ast.unparse(t)] = (ast.unparse(m.value) if m.value is not None else '', m.lineno)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            tg = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in tg:
                consts[ast.unparse(t)] = (ast.unparse(n.value) if n.value is not None else '', n.lineno)
        elif isinstance(n, ast.Expr):
            consts['<expr@%d>' % n.lineno] = (ast.unparse(n)[:200], n.lineno)
    return funcs, consts, lines

sf, sc, sl = collect(SRC)
ff, fc, fl = collect(FORK)
rows = []
for q in sorted(set(sf) | set(ff)):
    a = sf.get(q); b = ff.get(q)
    if a is None:
        st = 'added'; add = len(b.splitlines()); rem = 0
    elif b is None:
        st = 'removed'; add = 0; rem = len(a.splitlines())
    elif a == b:
        st = 'same'; add = rem = 0
    else:
        st = 'changed'
        d = list(difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=0))
        add = sum(1 for x in d if x.startswith('+') and not x.startswith('+++'))
        rem = sum(1 for x in d if x.startswith('-') and not x.startswith('---'))
    ratio = difflib.SequenceMatcher(None, a or '', b or '', autojunk=False).ratio() if st == 'changed' else (1.0 if st == 'same' else 0.0)
    rows.append(dict(func=q, status=st, src_line=sl.get(q), fork_line=fl.get(q), src_lines=len(a.splitlines()) if a else 0, fork_lines=len(b.splitlines()) if b else 0, added=add, removed=rem, ratio=round(ratio, 3)))
crow = []
for k in sorted(set(sc) | set(fc)):
    a = sc.get(k); b = fc.get(k)
    if a and b and a[0] == b[0]:
        continue
    if k.startswith('<expr@'):
        continue
    st = 'added' if a is None else 'removed' if b is None else 'changed'
    isstr = None
    v = (b or a)[0]
    crow.append(dict(name=k, status=st, src_line=a[1] if a else None, fork_line=b[1] if b else None, src_len=len(a[0]) if a else 0, fork_len=len(b[0]) if b else 0, ratio=round(difflib.SequenceMatcher(None, a[0] if a else '', b[0] if b else '', autojunk=False).ratio(), 3)))
json.dump(dict(funcs=rows, consts=crow), open(OUT, 'w'), indent=0)
from collections import Counter
print('functions:', Counter(r['status'] for r in rows))
print('constants differing:', Counter(r['status'] for r in crow))
# top-level expr diffs
se = sorted(v[0] for k, v in sc.items() if k.startswith('<expr@')); fe = sorted(v[0] for k, v in fc.items() if k.startswith('<expr@'))
print('top-level expr only in src:', [x[:100] for x in se if x not in fe])
print('top-level expr only in fork:', [x[:100] for x in fe if x not in se])
