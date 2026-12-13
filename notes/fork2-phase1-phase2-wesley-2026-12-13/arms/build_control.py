"""Build the control arm: the source's functions unchanged, plus fork_2 v17's spend guard and nothing else.

The source (forks/fork_2/control/agent_v8.py) and v17 (forks/fork_2/agent_v17.py) are read as text and parsed;
neither is imported or run. The arm is the source text with:

  * the guard's constants inserted after HEAVY (taken from v17);
  * thirteen functions replaced by v17's versions (each differs from the source only by the guard);
  * eight guard functions added (taken from v17).

The script then checks the result: against the source, exactly those functions differ and those are added; against
v17, every guard function is equal; no other constant changed. It prints the arm's size and SHA-256.

usage: python3 -I -B build_control.py OUT_PATH
"""
import ast
import hashlib
import sys

F = '/work/_tensor/oro/private/oro/forks/fork_2/'
SOURCE, FORK = F + 'control/agent_v8.py', F + 'agent_v17.py'
CONSTANTS = ['RUN_CAPS', 'CAP_SHARE', 'VALIDATOR_SHARE', 'SPEND_CEILING', 'SOFT_SHARE', 'GUESS_MARGIN', 'HEAVY_CHAR', 'IN_PRIOR', 'OUT_PRIOR',
             'OUT_PRIOR_OTHER', 'STEP_ROOM', 'AFFORD_FLOOR', 'AFFORD_SHARE']
REPLACED = ['_Limits.set_times', 'Runtime.start_counts', 'Runtime.heavy_guess', 'Runtime.think', 'Runtime.note_usage', 'Runtime.failed_call',
            'Request.start_forbid', 'Interview.ask_for_plan', 'Chains.trail_models', 'Ending.dear_review', 'Loom._state', 'Loom.run', 'Loom.turns']
ADDED = {   # new function -> the source function it is inserted after
    '_chars': '_words_held',
    'Runtime.call_guess': 'Runtime.heavy_guess', 'Runtime.heavy_plan_fits': 'Runtime.heavy_guess', 'Runtime.fits': 'Runtime.heavy_guess',
    'Runtime.key_spent': 'Runtime.think', 'Runtime.affordable_tokens': 'Runtime.think', 'Runtime.note_rates': 'Runtime.note_usage',
    'Loom.scale_calls': 'Loom.run',
}


def parse(text):
    tree = ast.parse(text)
    funcs, consts = {}, {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs[prefix + child.name] = child
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    walk(tree, '')
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                if isinstance(t, ast.Name):
                    consts[t.id] = node
    return tree, funcs, consts


def span(node):
    first = min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])])
    return first, node.end_lineno


def bare(node):
    """The function without its docstring, for comparison."""
    node = ast.parse(ast.unparse(node)).body[0]
    if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], 'value', None), ast.Constant) and isinstance(node.body[0].value.value, str):
        node.body = node.body[1:] or [ast.Pass()]
    return ast.dump(node)


src_text, fork_text = open(SOURCE).read(), open(FORK).read()
src_lines, fork_lines = src_text.split('\n'), fork_text.split('\n')
_, sf, sc = parse(src_text)
_, ff, fc = parse(fork_text)


def fork_text_of(name):
    a, b = span(ff[name])
    return fork_lines[a - 1:b]


edits = []   # (start line, end line, new lines): replace source lines [start, end] (1-based, inclusive); end < start inserts before start
for name in REPLACED:
    a, b = span(sf[name])
    edits.append((a, b, fork_text_of(name)))
after = {}
for name in sorted(ADDED, key=lambda n: ff[n].lineno):
    after.setdefault(ADDED[name], []).append(name)
for anchor, names in after.items():
    end = span(sf[anchor])[1]
    block = []
    for name in names:
        block += [''] + fork_text_of(name)
    if anchor in REPLACED:   # put the additions after the replaced function's new text
        i = next(k for k, e in enumerate(edits) if e[0] == span(sf[anchor])[0])
        edits[i] = (edits[i][0], edits[i][1], edits[i][2] + block)
    else:
        if not anchor.count('.'):
            block = [''] + block + ['']
        edits.append((end + 1, end, block))
heavy = sc['HEAVY']
const_lines = []
for name in sorted(CONSTANTS, key=lambda n: fc[n].lineno):
    node = fc[name]
    const_lines += fork_lines[node.lineno - 1:node.end_lineno]
edits.append((heavy.end_lineno + 1, heavy.end_lineno, const_lines))
out = list(src_lines)
for a, b, new in sorted(edits, key=lambda e: -e[0]):
    out[a - 1:b] = new
text = '\n'.join(out)
compile(text, 'control_sg', 'exec')
open(sys.argv[1], 'w').write(text)

# ---- checks
_, cf, cc = parse(text)
changed = sorted(n for n in sf if n in cf and bare(sf[n]) != bare(cf[n]))
added = sorted(n for n in cf if n not in sf)
lost = sorted(n for n in sf if n not in cf)
assert changed == sorted(REPLACED), (set(changed) ^ set(REPLACED))
assert added == sorted(ADDED), (set(added) ^ set(ADDED))
assert not lost, lost
for name in REPLACED + list(ADDED):
    assert bare(cf[name]) == bare(ff[name]), name
new_consts = sorted(k for k in cc if k not in sc)
assert new_consts == sorted(CONSTANTS), (set(new_consts) ^ set(CONSTANTS))
assert all(ast.dump(cc[k].value) == ast.dump(sc[k].value) for k in sc if cc[k].value is not None and sc[k].value is not None)
assert all(ast.dump(cc[k].value) == ast.dump(fc[k].value) for k in CONSTANTS)
top = lambda t: [ast.unparse(n) for n in ast.parse(t).body if not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign))]
assert top(text) == top(src_text), 'statements outside functions differ from the source'
# every name the guard functions use resolves somewhere in the arm
names = {n.id for name in REPLACED + list(ADDED) for n in ast.walk(cf[name]) if isinstance(n, ast.Name)}
defined = set(cc) | {n.split('.')[0] for n in cf} | {n.name for n in ast.parse(text).body if isinstance(n, ast.ClassDef)} | set(dir(__builtins__)) \
    | {a.asname or a.name.split('.')[0] for n in ast.parse(text).body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
local = {a.arg for name in REPLACED + list(ADDED) for a in ast.walk(cf[name]) if isinstance(a, ast.arg)} \
    | {t.id for name in REPLACED + list(ADDED) for n in ast.walk(cf[name]) for t in ast.walk(n) if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)}
unknown = sorted(names - defined - local)
attrs = sorted({n.attr for name in REPLACED + list(ADDED) for n in ast.walk(cf[name]) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'self'})
methods = {n.split('.')[-1] for n in cf}
set_attrs = {t.attr for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)) for t in ast.walk(n) if isinstance(t, ast.Attribute) and isinstance(t.ctx, ast.Store)}
missing = [a for a in attrs if a not in methods and a not in set_attrs]
print(f'functions: source {len(sf)}, arm {len(cf)}; changed {len(changed)}, added {len(added)}, constants added {len(new_consts)}')
print(f'names used by the guard functions that resolve nowhere in the arm: {unknown}')
print(f'self attributes used by the guard functions that the arm never sets or defines: {missing}')
data = text.encode()
print(f'bytes {len(data)}, sha256 {hashlib.sha256(data).hexdigest()}')
