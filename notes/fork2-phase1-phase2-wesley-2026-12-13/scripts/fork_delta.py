"""Every difference between fork_2 v17 and its source, function by function, as text to read.

Both files are parsed as text; nothing is imported or run. For each function changed: a unified diff of the two
normalised sources (ast.unparse). For each function only in v17, or only in the source: its normalised source and
the names of the functions that call it. Changed and new module constants are listed with their diff.

usage: python3 -I -B fork_delta.py OUT_DIR [version]
"""
import ast
import collections
import difflib
import os
import re
import sys

F = '/work/_tensor/oro/private/oro/forks/fork_2/'
out_dir = sys.argv[1]
version = sys.argv[2] if len(sys.argv) > 2 else 'v17'


def load(path):
    src = open(path).read()
    tree = ast.parse(src)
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
                if isinstance(t, ast.Name) and node.value is not None:
                    consts[t.id] = node.value
    return src, tree, funcs, consts


sa, ta, fa, ca = load(F + 'control/agent_v8.py')
sb, tb, fb, cb = load(F + f'agent_{version}.py')


def callers(funcs, name):
    short = name.split('.')[-1]
    hit = []
    for other, node in funcs.items():
        if other == name:
            continue
        for sub in ast.walk(node):
            if isinstance(sub, ast.Call):
                f = sub.func
                called = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
                if called == short:
                    hit.append(other)
                    break
    return sorted(set(hit))


changed = [n for n in fa if n in fb and ast.dump(fa[n]) != ast.dump(fb[n])]
new = [n for n in fb if n not in fa]
gone = [n for n in fa if n not in fb]
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, f'changed_functions_{version}.diff'), 'w') as f:
    for n in sorted(changed, key=lambda n: fb[n].lineno):
        la, lb = ast.unparse(fa[n]).splitlines(), ast.unparse(fb[n]).splitlines()
        f.write(f'\n######## {n}  (source line {fa[n].lineno}, {version} line {fb[n].lineno})\n')
        for line in difflib.unified_diff(la, lb, 'source', version, lineterm='', n=2):
            f.write(line + '\n')
with open(os.path.join(out_dir, f'new_functions_{version}.txt'), 'w') as f:
    for n in sorted(new, key=lambda n: fb[n].lineno):
        f.write(f'\n######## {n}  ({version} line {fb[n].lineno}); called from: {", ".join(callers(fb, n)) or "(no caller found by name)"}\n')
        f.write(ast.unparse(fb[n]) + '\n')
with open(os.path.join(out_dir, f'source_only_functions_{version}.txt'), 'w') as f:
    for n in sorted(gone, key=lambda n: fa[n].lineno):
        f.write(f'\n######## {n}  (source line {fa[n].lineno}); called in the source from: {", ".join(callers(fa, n)) or "(none)"}\n')
        f.write(ast.unparse(fa[n]) + '\n')
with open(os.path.join(out_dir, f'constants_{version}.diff'), 'w') as f:
    for k in sorted(cb):
        if k not in ca:
            text = ast.unparse(cb[k])
            f.write(f'\n######## only in {version}: {k} = {text[:600]}{" ..." if len(text) > 600 else ""}\n')
        elif ast.dump(ca[k]) != ast.dump(cb[k]):
            va = ast.literal_eval(ca[k]) if isinstance(ca[k], ast.Constant) else ast.unparse(ca[k])
            vb = ast.literal_eval(cb[k]) if isinstance(cb[k], ast.Constant) else ast.unparse(cb[k])
            f.write(f'\n######## changed: {k}\n')
            sa_ = re.split(r'(?<=[.;:])\s+', va) if isinstance(va, str) else [str(va)]
            sb_ = re.split(r'(?<=[.;:])\s+', vb) if isinstance(vb, str) else [str(vb)]
            for line in difflib.unified_diff(sa_, sb_, 'source', version, lineterm='', n=0):
                f.write(line + '\n')
# class-level and other statements outside functions that differ (e.g. _register calls)
def top_statements(tree):
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.Import, ast.ImportFrom)):
            continue
        out.append(ast.unparse(node))
    return out
ta_s, tb_s = top_statements(ta), top_statements(tb)
with open(os.path.join(out_dir, f'top_level_{version}.diff'), 'w') as f:
    for line in difflib.unified_diff(ta_s, tb_s, 'source', version, lineterm='', n=0):
        f.write(line[:400] + '\n')
    ia = sorted(ast.unparse(n) for n in ta.body if isinstance(n, (ast.Import, ast.ImportFrom)))
    ib = sorted(ast.unparse(n) for n in tb.body if isinstance(n, (ast.Import, ast.ImportFrom)))
    f.write(f'\nimports equal: {ia == ib}\n')
    for line in difflib.unified_diff(ia, ib, 'source', version, lineterm='', n=0):
        f.write(line + '\n')
print(f'changed {len(changed)}, new {len(new)}, source-only {len(gone)}')
