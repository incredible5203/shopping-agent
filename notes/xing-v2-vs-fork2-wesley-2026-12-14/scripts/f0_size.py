"""Size of a source after the removals of the fork plan's housekeeping (fork3-plan.md, section 5), step by step.

Removes by line range, in memory, and parses the result; nothing is imported, run or written unless --write is
given. Steps: 1 the units reach_static.py found unreached; 2 the module-level constants dead_constants.py's rule
finds unmentioned by reached code (a statement goes only when every name it binds is unmentioned); 3 the docstrings
of what is left; 4 the units named with --drop (whole functions or methods) and every simple statement that mentions
one of them. A removal that would leave a block empty puts `pass` in its place.

usage: python3 -I -B f0_size.py SOURCE REACH_OUT [--drop NAME ...] [--write OUT]
       (REACH_OUT: the --list output of reach_static.py)
"""
import ast
import re
import sys

args = sys.argv[1:]
out = None
if '--write' in args:
    at = args.index('--write')
    out = args[at + 1]
    del args[at:at + 2]
drop = []
if '--drop' in args:
    at = args.index('--drop')
    drop = args[at + 1:]
    del args[at:]
source, reach_out = args
src = open(source, encoding='utf-8').read()
dead_units = set()
for line in open(reach_out):
    m = re.match(r'\s+\d+\s+\d+\s+(\S+)$', line)
    if m:
        dead_units.add(m.group(1))


def units(tree):
    """(qualified name, node, the body list that holds it)"""
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield n.name, n, tree.body
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield f'{n.name}.{m.name}', m, n.body


def first_line(node):
    return min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])])


def cut(text, spans):
    """Remove 1-based inclusive line spans; a span given with an indent leaves `pass` at that indent."""
    lines = text.split('\n')
    for a, b, indent in sorted(spans, reverse=True):
        lines[a - 1:b] = [] if indent is None else [' ' * indent + 'pass']
    return '\n'.join(lines)


def span_of(node, body):
    """The node's lines; `pass` is left when it is the only statement of its block."""
    return (first_line(node), node.end_lineno, node.col_offset if len(body) == 1 else None)


def report(label, text, before):
    ast.parse(text)
    size = len(text.encode('utf-8'))
    print(f'   {label:74s} -{before - size:6d}   left {size}')
    return size


size = len(src.encode('utf-8'))
print(f'{source}: {size} bytes')
text = src

# 1. unreached units
tree = ast.parse(text)
spans = [span_of(node, body) for name, node, body in units(tree) if name in dead_units]
found = {name for name, node, body in units(tree) if name in dead_units}
text = cut(text, spans)
size = report(f'1 units not reached: {len(spans)} of the {len(dead_units)} listed', text, size)
if dead_units - found:
    print('     listed and not found:', sorted(dead_units - found))

# 2. module-level constants no reached code mentions (the rule of dead_constants.py, applied to what is left)
tree = ast.parse(text)
consts, mentioned = {}, set()


def names_of(n):
    """The names a module-level assignment binds, when it binds plain names or tuples of them and nothing else."""
    targets = n.targets if isinstance(n, ast.Assign) else [n.target]
    names = []
    for t in targets:
        if isinstance(t, ast.Name):
            names.append(t.id)
        elif isinstance(t, ast.Tuple) and all(isinstance(e, ast.Name) for e in t.elts):
            names += [e.id for e in t.elts]
        else:
            return []
    return names


for n in tree.body:
    if isinstance(n, (ast.Assign, ast.AnnAssign)):
        names = names_of(n)
        if names:
            for name in names:
                consts[name] = n
            continue
    for x in ast.walk(n):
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
dead = [c for c in consts if c not in live and not c.startswith('__')]
nodes = {id(consts[c]): consts[c] for c in dead}
whole = [n for n in nodes.values() if all(name in dead for name in names_of(n))]
text = cut(text, [(n.lineno, n.end_lineno, None) for n in whole])
size = report(f'2 module-level constants no reached code mentions: {len(dead)} names, {len(whole)} statements removed whole', text, size)
partly = [n for n in nodes.values() if n not in whole]
if partly:
    print(f'     statements that bind a dead name beside a live one, left as they are: {len(partly)}; their dead names: '
          + ', '.join(sorted(name for n in partly for name in names_of(n) if name in dead)))

# 3. docstrings
tree = ast.parse(text)
spans = []
for node in ast.walk(tree):
    if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
        d = node.body[0]
        if isinstance(d, ast.Expr) and isinstance(d.value, ast.Constant) and isinstance(d.value.value, str):
            spans.append((d.lineno, d.end_lineno, d.col_offset if len(node.body) == 1 else None))
text = cut(text, spans)
size = report(f'3 docstrings: {len(spans)}', text, size)

# 4. named units and the simple statements that mention them
if drop:
    tree = ast.parse(text)
    spans, kept = [], []
    short = {d.split('.')[-1] for d in drop}
    for name, node, body in units(tree):
        if name in drop or name.split('.')[-1] in drop:
            spans.append(span_of(node, body))
    covered = lambda n: any(a <= n.lineno and n.end_lineno <= b for a, b, _ in spans)

    def walk(body):
        for st in body:
            if covered(st):
                continue
            inner = [getattr(st, f) for f in ('body', 'orelse', 'finalbody') if getattr(st, f, None)]
            inner += [h.body for h in getattr(st, 'handlers', [])]
            if inner and not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                head = [x for f in ('test', 'iter', 'items') if getattr(st, f, None) is not None
                        for v in ([getattr(st, f)] if not isinstance(getattr(st, f), list) else getattr(st, f)) for x in ast.walk(v)]
                if any((isinstance(x, ast.Name) and x.id in short) or (isinstance(x, ast.Attribute) and x.attr in short) for x in head):
                    kept.append((st.lineno, 'a compound statement tests it; left for the builder'))
                for b in inner:
                    walk(b)
            elif inner:
                for b in inner:
                    walk(b)
            elif any((isinstance(x, ast.Name) and x.id in short) or (isinstance(x, ast.Attribute) and x.attr in short) for x in ast.walk(st)):
                spans.append(span_of(st, body))

    walk(tree.body)
    text = cut(text, spans)
    size = report(f'4 named units and the statements that mention them: {len(spans)} spans for {len(drop)} names', text, size)
    for line, why in kept:
        print(f'     line {line} of the text at this step: {why}')

tree = ast.parse(text)
names = {name for name, node, body in units(tree)}
print(f"   parses: yes; holds agent_main: {'agent_main' in names}; units left {len(names)}; lines {text.count(chr(10)) + 1}")
if out:
    open(out, 'w', encoding='utf-8').write(text)
    print(f'   written to {out}')
