"""Names (functions, methods, self attributes, module constants) referenced in v15 but referenced nowhere in v16 except
their own definition/assignment: what only the removed pick_swap code used. Parse only."""
import ast, collections
from pathlib import Path
F = Path('/work/_tensor/oro/private/oro/forks/fork_2')
def uses(path):
    t = ast.parse(path.read_text())
    loads, defs, stores = collections.Counter(), set(), collections.Counter()
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs.add(n.name)
        elif isinstance(n, ast.Attribute):
            (stores if isinstance(n.ctx, ast.Store) else loads)[n.attr] += 1
        elif isinstance(n, ast.Name):
            (stores if isinstance(n.ctx, ast.Store) else loads)[n.id] += 1
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier():
            loads[n.value] += 1
    return loads, defs, stores
l15, d15, s15 = uses(F / 'agent_v15.py'); l16, d16, s16 = uses(F / 'agent_v16.py')
names = (d15 | set(s15)) 
gone_refs = sorted(n for n in names if l15[n] > 0 and l16[n] == 0)
print('defined/assigned names loaded in v15 but never loaded in v16:', gone_refs)
for n in gone_refs:
    print(f'  {n}: v15 loads {l15[n]}, v16 loads {l16[n]}, v16 defined {n in d16}, v16 stores {s16[n]}')
changed = sorted(n for n in set(l15) | set(l16) if l15[n] != l16[n])
print('names whose load count changed v15 -> v16:', {n: (l15[n], l16[n]) for n in changed})
