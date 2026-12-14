"""Nearest relatives of a source among archived sources, by identical function bodies (syntax-tree hash). Parses only."""
import ast, glob, hashlib, json, os, sys

def units(path):
    src = open(path, encoding='utf-8', errors='replace').read()
    try:
        t = ast.parse(src)
    except SyntaxError:
        return None
    out = {}
    def add(prefix, node):
        for n in node.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                h = hashlib.sha1(ast.dump(n, include_attributes=False).encode()).hexdigest()
                out[prefix + n.name] = h
            elif isinstance(n, ast.ClassDef):
                add(prefix + n.name + '.', n)
    add('', t)
    return out

target = sys.argv[1]
T = units(target)
Th = set(T.values())
rows = []
for p in sys.argv[2:]:
    for q in glob.glob(p):
        U = units(q)
        if not U:
            continue
        Uh = set(U.values())
        same_body = len(Th & Uh)
        same_name = len(set(T) & set(U))
        d = os.path.dirname(q)
        meta = json.load(open(d + '/metadata.json')) if os.path.exists(d + '/metadata.json') else {}
        rows.append((same_body, same_name, len(U), meta.get('agent_name') or os.path.basename(q), meta.get('version_number'), (meta.get('submitted_at') or '')[:10], q))
rows.sort(reverse=True)
print('target units', len(T))
for r in rows[:int(os.environ.get('TOP', '25'))]:
    print(f"identical bodies {r[0]:5d}  same names {r[1]:5d}  units {r[2]:5d}  {r[3]} v{r[4]} {r[5]}  {r[6]}")
