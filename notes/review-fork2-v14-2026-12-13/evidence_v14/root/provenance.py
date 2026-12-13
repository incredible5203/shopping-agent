import ast, json, sys
D = '/work/_tensor/oro/private/oro/forks/fork_2/'
def strip_doc(node):
    b = node.body
    if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], 'value', None), ast.Constant) and isinstance(b[0].value.value, str):
        node.body = b[1:] or [ast.Pass()]
def collect(path):
    t = ast.parse(open(path).read()); f = {}
    for n in t.body:
        if isinstance(n, ast.FunctionDef):
            strip_doc(n); f[n.name] = ast.unparse(n)
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef):
                    strip_doc(m); f[n.name + '.' + m.name] = ast.unparse(m)
        elif isinstance(n, ast.Assign):
            for x in n.targets:
                f['CONST ' + ast.unparse(x)] = ast.unparse(n.value)
    return f
src = collect(D + 'control/agent_v8.py')
v14 = collect(D + 'agent.py')
vers = {f'v{i}': collect(D + f'agent_v{i}.py') for i in range(0, 14)}
out = {}
for q in sorted(set(src) | set(v14)):
    if src.get(q) == v14.get(q): continue
    row = {}
    for v, f in vers.items():
        a = f.get(q)
        if a == v14.get(q): row[v] = '='     # same as v14
        elif a == src.get(q): row[v] = '.'   # as source (or absent in both)
        else: row[v] = '~'                   # a different departure
    out[q] = row
json.dump(out, open(sys.argv[1], 'w'), indent=0)
order = [f'v{i}' for i in range(14)]
print('legend: = same as v14, . as source/absent, ~ different departure; columns', ' '.join(order))
for q, row in out.items():
    print(f'{q:45}', ''.join(row[v] for v in order))
