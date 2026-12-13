"""Static side-effect scan of what v15's pick_swap runs on its no-swap path (parse only; nothing imported).

Roots: the calls pick_swap makes before it decides to swap: cart_ids, line_items, item_pick, price_of,
proven_candidates, others_cost (plus left, tail). Closure over self.<method>(...) calls resolved by Loom's MRO
(by name). Flags any write to self state: attribute assignment, subscript assignment, augmented assignment,
mutating method calls on self attributes, self.trace.append, self.act(...).
"""
import ast, sys
from pathlib import Path
src = Path(sys.argv[1]).read_text()
tree = ast.parse(src)
classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
def mro(name, out=None):
    out = [] if out is None else out
    if name in out or name not in classes: return out
    out.append(name)
    for b in classes[name].bases:
        if isinstance(b, ast.Name): mro(b.id, out)
    return out
order = mro('Loom')
methods = {}
for c in order:
    for s in classes[c].body:
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)) and s.name not in methods:
            methods[s.name] = (c, s)
MUT = {'append', 'add', 'update', 'extend', 'pop', 'setdefault', 'clear', 'discard', 'remove', 'insert', 'popitem', 'appendleft'}
def self_attr(node):
    # returns attribute name if node is self.X or self.X[...] chain
    while isinstance(node, ast.Subscript): node = node.value
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == 'self':
        return node.attr
    return None
def scan(fn):
    calls, writes = set(), []
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            f = n.func
            if isinstance(f.value, ast.Name) and f.value.id == 'self':
                calls.add(f.attr)
                if f.attr in ('act', 'ask', 'say', 'model', 'call_model', 'infer'):
                    writes.append(f'call self.{f.attr} (line {n.lineno})')
            a = self_attr(f.value)
            if a is not None and f.attr in MUT:
                writes.append(f'self.{a}.{f.attr}(...) (line {n.lineno})')
        if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in targets:
                for tt in (t.elts if isinstance(t, ast.Tuple) else [t]):
                    a = self_attr(tt)
                    if a is not None:
                        writes.append(f'assign self.{a}{"[...]" if isinstance(tt, ast.Subscript) else ""} (line {n.lineno})')
    return calls, writes
roots = ['cart_ids', 'line_items', 'item_pick', 'price_of', 'proven_candidates', 'others_cost', 'left', 'tail']
seen, stack = set(), list(roots)
while stack:
    m = stack.pop()
    if m in seen or m not in methods: continue
    seen.add(m)
    calls, _ = scan(methods[m][1])
    stack += [c for c in calls if c in methods]
print('MRO:', order)
print('closure size:', len(seen))
for m in sorted(seen):
    c, fn = methods[m]
    _, w = scan(fn)
    decos = [ast.unparse(d) for d in fn.decorator_list]
    if w or decos:
        print(f'{m} [{c}:{fn.lineno}] decorators={decos} writes={w}')
print('pure (no self write):', sorted(m for m in seen if not scan(methods[m][1])[1]))
