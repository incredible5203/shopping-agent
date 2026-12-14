"""Unit-by-unit trace of a source against its ancestors: for every function or method, the first ancestor (oldest
first) that already holds the identical body, or 'new'/'changed'. Parses only; nothing is imported or run.

usage: python3 -I -B unit_trace.py TARGET LABEL=PATH [LABEL=PATH ...]   (ancestors oldest first)
"""
import ast
import collections
import hashlib
import sys


def units(path):
    src = open(path, encoding='utf-8').read()
    t = ast.parse(src)
    out = {}

    def add(prefix, node):
        for n in node.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[prefix + n.name] = (hashlib.sha1(ast.dump(n, include_attributes=False).encode()).hexdigest(), n.lineno, n.end_lineno)
            elif isinstance(n, ast.ClassDef):
                add(prefix + n.name + '.', n)
    add('', t)
    return out


target = units(sys.argv[1])
anc = [(a.split('=', 1)[0], units(a.split('=', 1)[1])) for a in sys.argv[2:]]
status = {}
for name, (h, lo, hi) in target.items():
    first_same = next((lab for lab, u in anc if name in u and u[name][0] == h), None)
    first_named = next((lab for lab, u in anc if name in u), None)
    if first_same:
        status[name] = ('same since ' + first_same, first_named)
    elif first_named:
        status[name] = ('changed after ' + [lab for lab, u in anc if name in u][-1], first_named)
    else:
        status[name] = ('new', None)
count = collections.Counter(s for s, _ in status.values())
lines = collections.Counter()
for name, (h, lo, hi) in target.items():
    lines[status[name][0]] += hi - lo + 1
print('units', len(target))
for k in sorted(count):
    print(f'  {k:28s} units {count[k]:4d}  lines {lines[k]:6d}')
born = collections.Counter(f or 'new' for _, f in status.values())
print('first appearance of the name:', dict(born))
if '--list' in sys.argv or True:
    print()
    for name, (h, lo, hi) in sorted(target.items(), key=lambda kv: kv[1][1]):
        print(f'{lo:6d}-{hi:<6d} {hi - lo + 1:4d}  {status[name][0]:26s} born {status[name][1] or "-":8s} {name}')
