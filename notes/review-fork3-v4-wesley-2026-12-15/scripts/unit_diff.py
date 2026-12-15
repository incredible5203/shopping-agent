"""What changed between two agent files, unit by unit, read by syntax tree (nothing is imported or run).

A unit is a module-level function or a method of a module-level class. Units are compared by the sha1 of their
`ast.dump`; module-level statements and the non-function statements of each class body are compared the same way.
For every changed or added unit the source diff is printed.

usage: python3 -I -B unit_diff.py OLD_AGENT NEW_AGENT
"""
import ast
import difflib
import hashlib
import sys


def read(path):
    src = open(path, encoding='utf-8').read()
    tree = ast.parse(src)
    lines = src.split('\n')
    units, others = {}, {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            units[n.name] = n
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    units[f'{n.name}.{m.name}'] = m
                else:
                    others.setdefault(f'class {n.name}', []).append(ast.dump(m))
        else:
            others.setdefault('module', []).append(ast.dump(n))
    return units, others, lines


h = lambda node: hashlib.sha1(ast.dump(node).encode()).hexdigest()
a, oa, la = read(sys.argv[1])
b, ob, lb = read(sys.argv[2])
changed = sorted(k for k in a if k in b and h(a[k]) != h(b[k]))
added = sorted(k for k in b if k not in a)
removed = sorted(k for k in a if k not in b)
print(f'old {sys.argv[1]}\nnew {sys.argv[2]}')
print(f'units: old {len(a)}, new {len(b)}; changed {len(changed)}, added {len(added)}, removed {len(removed)}')
print('   changed:', changed)
print('   added:', added)
print('   removed:', removed)
for scope in sorted(set(oa) | set(ob)):
    x, y = oa.get(scope, []), ob.get(scope, [])
    print(f'other statements in {scope}: old {len(x)}, new {len(y)}; only in new {len(set(y) - set(x))}, only in old {len(set(x) - set(y))}')
for name in changed + added:
    na, nb = a.get(name), b[name]
    old = '\n'.join(la[na.lineno - 1:na.end_lineno]) if na else ''
    new = '\n'.join(lb[nb.lineno - 1:nb.end_lineno])
    print(f'\n=== {name} (old line {na.lineno if na else "-"}, new line {nb.lineno})')
    if not old:
        print(new)
        continue
    for line in difflib.unified_diff(old.split('\n'), new.split('\n'), 'old', 'new', lineterm='', n=2):
        print(line[:240])
