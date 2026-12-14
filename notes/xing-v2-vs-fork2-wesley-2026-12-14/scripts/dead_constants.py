"""Module-level constants of a source that no reached function mentions (after reach_static.py's reading of what is
reached), with their bytes; and the string constants that name the lineage. Parses only.

A constant is live when a reached function, a class body or the value of another live constant mentions its name.

usage: python3 -I -B dead_constants.py SOURCE REACH_OUT [WORD ...]     (REACH_OUT: the --list output of reach_static.py)
"""
import ast
import re
import sys

source, reach_out, words = sys.argv[1], sys.argv[2], sys.argv[3:]
src = open(source, encoding='utf-8').read()
lines = src.split('\n')
tree = ast.parse(src)
dead_units = set()
for line in open(reach_out):
    m = re.match(r'\s+\d+\s+\d+\s+(\S+)$', line)
    if m:
        dead_units.add(m.group(1))
size = lambda n: sum(len(l.encode()) + 1 for l in lines[n.lineno - 1:n.end_lineno])
consts = {}
live_code = []
for n in tree.body:
    if isinstance(n, (ast.Assign, ast.AnnAssign)):
        targets = n.targets if isinstance(n, ast.Assign) else [n.target]
        names = [t.id for t in targets if isinstance(t, ast.Name)] + [e.id for t in targets if isinstance(t, ast.Tuple) for e in t.elts if isinstance(e, ast.Name)]
        for name in names:
            consts[name] = n
    elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if n.name not in dead_units:
            live_code.append(n)
    elif isinstance(n, ast.ClassDef):
        for m in n.body:
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if f'{n.name}.{m.name}' not in dead_units:
                    live_code.append(m)
            else:
                live_code.append(m)
    else:
        live_code.append(n)
mentioned = set()
for node in live_code:
    for x in ast.walk(node):
        if isinstance(x, ast.Name):
            mentioned.add(x.id)
live = {c for c in consts if c in mentioned}
changed = True
while changed:
    changed = False
    for c in list(live):
        value = getattr(consts[c], 'value', None)
        for x in ast.walk(value) if value is not None else []:
            if isinstance(x, ast.Name) and x.id in consts and x.id not in live:
                live.add(x.id)
                changed = True
dead = sorted((c for c in consts if c not in live and not c.startswith('__')), key=lambda c: -size(consts[c]))
seen, total = set(), 0
for c in dead:
    if id(consts[c]) not in seen:
        seen.add(id(consts[c]))
        total += size(consts[c])
print(f'{source}: module-level constants {len(consts)}; mentioned by no reached code {len(dead)}, {total} bytes')
print('   largest:', ', '.join(f'{c} {size(consts[c])}' for c in dead[:24]))
for w in words:
    hits = [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.search(r'\b' + re.escape(w) + r'\b', n.value)]
    print(f"   string constants holding the word {w!r}: {len(hits)}; lines {sorted({l for l, _ in hits})[:30]}")
