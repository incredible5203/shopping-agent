"""Static reachability of a source's functions from agent_main, by names (an upper bound: a function counts as
reached when any reached function mentions its name as a name or an attribute). Inside a class's methods, self.x
resolves to that class only; a method called on the result of km_engine() resolves to KmAsk; any other attribute x
resolves to every class's method x. Module-level statements
(constants built by calls, tables of functions) are roots as well. Also sizes: docstrings, and source bytes of the
units not reached. Parses only; nothing is imported or run.

usage: python3 -I -B reach_static.py SOURCE [--list] [--strings]
"""
import ast
import sys

path = sys.argv[1]
STRINGS = '--strings' in sys.argv     # count a string equal to a method's name as a mention (for sources that call by name)
src = open(path, encoding='utf-8').read()
lines = src.split('\n')
tree = ast.parse(src)
units = {}       # qualified name -> node
owner = {}       # qualified name -> class name or ''
methods = {}     # bare method name -> [qualified]
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
        units[n.name] = n
        owner[n.name] = ''
    elif isinstance(n, ast.ClassDef):
        for m in n.body:
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = n.name + '.' + m.name
                units[q] = m
                owner[q] = n.name
                methods.setdefault(m.name, []).append(q)
classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
ENGINE = {'km_engine': 'KmAsk'}    # a call of this method returns an object of that class


def mentions(node, cls):
    out = set()
    for x in ast.walk(node):
        if isinstance(x, ast.Name):
            if x.id in units:
                out.add(x.id)
            if x.id in classes:                      # a class used: its __init__
                if x.id + '.__init__' in units:
                    out.add(x.id + '.__init__')
        elif isinstance(x, ast.Attribute):
            name = x.attr
            if name in methods:
                own = cls + '.' + name if cls else ''
                if cls and isinstance(x.value, ast.Name) and x.value.id == 'self':
                    if own in units:                 # self.x inside a class: that class's method only
                        out.add(own)
                elif isinstance(x.value, ast.Call) and isinstance(x.value.func, ast.Attribute) and x.value.func.attr in ENGINE:
                    out.update(q for q in methods[name] if q.startswith(ENGINE[x.value.func.attr] + '.'))
                else:
                    out.update(methods[name])
        elif STRINGS and isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value in methods:   # getattr by name
            out.update(methods[x.value])
    return out


roots = set()
for n in tree.body:
    if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        roots |= mentions(n, '')
    elif isinstance(n, ast.ClassDef):
        for m in n.body:
            if not isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                roots |= mentions(m, n.name)
roots.add('agent_main')
seen, todo = set(), [r for r in roots if r in units]
while todo:
    u = todo.pop()
    if u in seen:
        continue
    seen.add(u)
    for v in mentions(units[u], owner[u]):
        if v not in seen:
            todo.append(v)
size = lambda node: sum(len(l.encode()) + 1 for l in lines[node.lineno - 1:node.end_lineno])
doc = 0
for q, node in units.items():
    d = node.body[0] if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], 'value', None), ast.Constant) and isinstance(node.body[0].value.value, str) else None
    if d is not None:
        doc += sum(len(l.encode()) + 1 for l in lines[d.lineno - 1:d.end_lineno])
total = len(src.encode())
dead = [q for q in units if q not in seen]
print(f'{path}: {total} bytes, units {len(units)}, reached from agent_main {len(seen)}, not reached {len(dead)}')
print(f'   bytes in units not reached: {sum(size(units[q]) for q in dead)}; bytes of docstrings: {doc}')
for cls in [''] + list(classes):
    mine = [q for q in units if owner[q] == cls]
    d = [q for q in mine if q not in seen]
    print(f"   {cls or 'module level':14s}: units {len(mine):4d}, bytes {sum(size(units[q]) for q in mine):7d}; not reached {len(d):4d}, bytes {sum(size(units[q]) for q in d):7d}")
if '--list' in sys.argv:
    for q in sorted(dead, key=lambda q: -size(units[q])):
        print(f'      {size(units[q]):6d}  {units[q].lineno:6d}  {q}')
