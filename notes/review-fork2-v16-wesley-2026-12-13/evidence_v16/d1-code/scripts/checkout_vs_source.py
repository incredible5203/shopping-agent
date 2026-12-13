"""Compare the checkout path of v16 with the source (control/agent_v8.py), both parsed as text only.
1. buy_holds: unified diff of ast.unparse.
2. callers of buy_holds and the functions on the checkout call site (the method that calls buy_holds), diffed.
3. methods named in either version's checkout-call-site closure that exist only in the fork."""
import ast, difflib, sys
from pathlib import Path
F = Path('/work/_tensor/oro/private/oro/forks/fork_2')
def load(p):
    t = ast.parse(Path(p).read_text())
    classes = {n.name: n for n in t.body if isinstance(n, ast.ClassDef)}
    def mro(name, out):
        if name in out or name not in classes: return out
        out.append(name)
        for b in classes[name].bases:
            if isinstance(b, ast.Name): mro(b.id, out)
        return out
    meth = {}
    for c in mro('Loom', []):
        for s in classes[c].body:
            if isinstance(s, ast.FunctionDef) and s.name not in meth: meth[s.name] = s
    return meth
src, v16, v15 = load(F/'control/agent_v8.py'), load(F/'agent_v16.py'), load(F/'agent_v15.py')
def ud(a, b, n=0):
    return '\n'.join(difflib.unified_diff(ast.unparse(a).splitlines(), ast.unparse(b).splitlines(), 'source', 'v16', lineterm='', n=n))
print('=== buy_holds: source vs v16')
print(ud(src['buy_holds'], v16['buy_holds']))
print('=== buy_holds: v15 vs v16')
print('\n'.join(difflib.unified_diff(ast.unparse(v15['buy_holds']).splitlines(), ast.unparse(v16['buy_holds']).splitlines(), 'v15', 'v16', lineterm='', n=0)))
def callers(meth, name):
    out = []
    for k, f in meth.items():
        for n in ast.walk(f):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == name and isinstance(n.func.value, ast.Name) and n.func.value.id == 'self':
                out.append((k, n.lineno)); break
    return out
for nm in ('buy_holds', 'silent_hold', 'proven_basket', 'order_proven', 'swap_line', 'proven_candidates', 'others_cost', 'cart_basket', 'refusal_stands', 'sound_end', 'refused_again'):
    print(f'callers of {nm}: source={callers(src, nm) if nm in src else "absent"} | v16={callers(v16, nm) if nm in v16 else "absent"}')
# fork-only methods named within the buy_holds caller(s) and in buy_holds itself (direct self calls)
def direct(f):
    return sorted({n.func.attr for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == 'self'})
for site in ['buy_holds'] + [k for k, _ in callers(v16, 'buy_holds')]:
    d16 = direct(v16[site]); ds = direct(src[site]) if site in src else []
    print(f'=== self-calls in {site}: fork-only (absent from source) {[c for c in d16 if c not in src]} ; v16-not-source-site {[c for c in d16 if c not in ds]} ; source-not-v16-site {[c for c in ds if c not in d16]}')
for site in [k for k, _ in callers(v16, 'buy_holds')]:
    if site in src:
        print(f'=== {site}: source vs v16 (ast.unparse diff, 0 context)')
        print(ud(src[site], v16[site]))
    else:
        print(f'=== {site}: fork-only')
