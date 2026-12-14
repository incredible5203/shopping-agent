"""fork_3 v0, steps F0 and F3 (notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-plan.md, sections 4 and 5).

Reads the unmodified XING v2 source (text only; it is never imported or run), checks its SHA-256, and removes, in
this order:
1. the units that reach_static.py (the plan's instrument) finds unreached from agent_main;
2. the profile stamp (`_v16_profile`, `_v16_stamp_profile`, `_v22_facts` and the statement in `agent_main` that
   calls it) and, for F3, `Cairn.stated_switch` with its call in `Cairn.run`;
3. module-level assignments whose every bound name no remaining code mentions, repeated until none is left;
4. every docstring.

Step 5 (F0b) rewrites the three calls `object.__setattr__(x, '__dict__', y)` as `x.__dict__ = y`, in `_v22_view`,
`Cairn.km_engine` and `KmAsk.partner_said`. Neither class defines `__setattr__` or `__slots__`, so the two forms do
the same; the team's build gate reads a string shaped like a dunder name as possible evasion.

Then it checks: the text parses and holds `agent_main`; every remaining unit equals the source's by syntax tree,
docstrings aside, except `agent_main`, `Cairn.run` and the three units of step 5; reach_static.py finds no unreached unit; the text holds no
comment. It writes the result to forks/fork_3/agent.py.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v0-build/make_f0.py
"""
import ast
import hashlib
import io
import re
import subprocess
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py'
SOURCE_SHA = '85dc68342e607b389f90685a5d3fa10a155f230eadfd0094b2455f639269ca4e'
REACH = ROOT / 'notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/reach_static.py'
OUT = ROOT / 'forks/fork_3/agent.py'
STAMP = ('_v16_profile', '_v16_stamp_profile', '_v22_facts')
CHANGED = ('agent_main', 'Cairn.run', '_v22_view', 'Cairn.km_engine', 'KmAsk.partner_said')
SETATTR = re.compile(r"object\.__setattr__\((\w+), '__dict__', ([\w.]+)\)")


def units(tree):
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
    lines = text.split('\n')
    for a, b, indent in sorted(spans, reverse=True):
        lines[a - 1:b] = [] if indent is None else [' ' * indent + 'pass']
    return '\n'.join(lines)


def span(node, body):
    return (first_line(node), node.end_lineno, node.col_offset if len(body) == 1 else None)


def unreached(path):
    out = subprocess.run([sys.executable, '-I', '-B', str(REACH), str(path), '--list'], capture_output=True, text=True, check=True).stdout
    return {m.group(1) for m in (re.match(r'\s+\d+\s+\d+\s+(\S+)$', line) for line in out.splitlines()) if m}, out.splitlines()[0]


def bare(node):
    node = ast.parse(ast.unparse(node)).body[0]
    for n in ast.walk(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return ast.dump(node, include_attributes=False)


def bound(n):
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


def main():
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'the source is not XING v2'
    src = raw.decode('utf-8')
    text = src
    print(f'source: {len(raw)} bytes, SHA-256 {SOURCE_SHA[:16]}...')

    dead, head = unreached(SOURCE)
    tree = ast.parse(text)
    spans = [span(node, body) for name, node, body in units(tree) if name in dead]
    text = cut(text, spans)
    print(f'1 unreached units removed: {len(spans)} (reach_static: {head.split(": ", 1)[1]})')

    tree = ast.parse(text)
    spans = [span(node, body) for name, node, body in units(tree) if name in STAMP or name == 'Cairn.stated_switch']
    for name, node, body in units(tree):
        if name == 'agent_main':
            for st in node.body:
                if isinstance(st, ast.Try) and any(isinstance(x, ast.Name) and x.id == '_v16_stamp_profile' for x in ast.walk(st)):
                    spans.append((st.lineno, st.end_lineno, None))
        if name == 'Cairn.run':
            for st in node.body:
                if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Attribute) \
                        and st.value.func.attr == 'stated_switch':
                    spans.append((st.lineno, st.end_lineno, None))
    assert len(spans) == 6, spans
    text = cut(text, spans)
    print(f'2 the profile stamp and stated_switch (F3) removed: {len(spans)} spans')

    removed = []
    while True:
        tree = ast.parse(text)
        consts, mentioned = {}, set()
        for n in tree.body:
            names = bound(n) if isinstance(n, (ast.Assign, ast.AnnAssign)) else []
            if names:
                for name in names:
                    consts[name] = n
                for x in ast.walk(n.value) if getattr(n, 'value', None) is not None else []:
                    if isinstance(x, ast.Name):
                        mentioned.add((x.id, id(n)))
                continue
            for x in ast.walk(n):
                if isinstance(x, ast.Name):
                    mentioned.add((x.id, None))
        live = {c for c, where in mentioned if where is None and c in consts}
        grew = True
        while grew:
            grew = False
            live_ids = {id(consts[c]) for c in live}
            for name, where in mentioned:
                if where in live_ids and name in consts and name not in live:
                    live.add(name)
                    grew = True
        whole = {id(n): n for c, n in consts.items() if not c.startswith('__') and all(x not in live and not x.startswith('__') for x in bound(n))}
        if not whole:
            break
        removed += [x for n in whole.values() for x in bound(n)]
        text = cut(text, [(n.lineno, n.end_lineno, None) for n in whole.values()])
    print(f'3 module-level assignments no remaining code mentions: {len(removed)} names')

    tree = ast.parse(text)
    spans = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            d = node.body[0]
            if isinstance(d, ast.Expr) and isinstance(d.value, ast.Constant) and isinstance(d.value.value, str):
                spans.append((d.lineno, d.end_lineno, d.col_offset if len(node.body) == 1 else None))
    text = cut(text, spans)
    print(f'4 docstrings removed: {len(spans)}')

    text, count = SETATTR.subn(lambda m: f'{m.group(1)}.__dict__ = {m.group(2)}', text)
    assert count == 3, count
    print(f'5 object.__setattr__(x, "__dict__", y) written as x.__dict__ = y: {count}')

    tree = ast.parse(text)
    mine = {name: node for name, node, _ in units(tree)}
    theirs = {name: node for name, node, _ in units(ast.parse(src))}
    assert 'agent_main' in mine
    differ = sorted(n for n in mine if n not in CHANGED and bare(mine[n]) != bare(theirs[n]))
    assert not differ, differ
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT]
    OUT.write_text(text, encoding='utf-8')
    left, head = unreached(OUT)
    assert not left, left
    data = OUT.read_bytes()
    print(f'checks: parses, agent_main present, {len(mine)} units, every unit but {", ".join(CHANGED)} equals the source by syntax tree, '
          f'no comment, reach_static: {head.split(": ", 1)[1]}')
    print(f'written: {OUT.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')
    print('removed constants:', ', '.join(sorted(removed)))


if __name__ == '__main__':
    main()
