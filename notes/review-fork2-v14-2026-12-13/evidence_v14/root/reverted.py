"""Items that differ from the source in v0 or v8 (race-50 / race-51 entrants) but are back to the source (or gone) in v14."""
import ast, sys
D = '/work/_tensor/oro/private/oro/forks/fork_2/'
def collect(path):
    t = ast.parse(open(path).read()); f = {}
    for n in t.body:
        if isinstance(n, ast.FunctionDef): f[n.name] = ast.unparse(n)
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, ast.FunctionDef): f[n.name + '.' + m.name] = ast.unparse(m)
        elif isinstance(n, ast.Assign):
            for x in n.targets: f['CONST ' + ast.unparse(x)] = ast.unparse(n.value)
    return f
src = collect(D + 'control/agent_v8.py'); v14 = collect(D + 'agent.py')
for v in ('v0', 'v8'):
    f = collect(D + f'agent_{v}.py')
    gone = [q for q in f if f.get(q) != src.get(q) and v14.get(q) == src.get(q)]
    print(v, 'departures no longer in v14:', len(gone)); print('   ', sorted(gone))
