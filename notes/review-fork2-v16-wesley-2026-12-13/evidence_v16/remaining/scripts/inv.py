"""AST inventory vs the source (read as text, parsed, never executed): functions/methods changed, added, removed
(docstrings stripped; decorators included), and module-level constants added/changed. Usage: inv.py SOURCE FORK"""
import ast, sys
sys.dont_write_bytecode = True
def strip(node):
    for n in ast.walk(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], 'value', None), ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return node
def inv(path):
    t = ast.parse(open(path).read())
    funcs, consts = {}, {}
    for node in t.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs[node.name] = ast.dump(strip(node))
        elif isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    funcs[node.name + '.' + f.name] = ast.dump(strip(f))
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            tg = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(tg, ast.Name):
                consts[tg.id] = ast.dump(node.value) if node.value else ''
    return funcs, consts
sf, sc = inv(sys.argv[1]); ff, fc = inv(sys.argv[2])
changed = [k for k in ff if k in sf and ff[k] != sf[k]]
added = [k for k in ff if k not in sf]; removed = [k for k in sf if k not in ff]
cadd = [k for k in fc if k not in sc]; cchg = [k for k in fc if k in sc and fc[k] != sc[k]]; crem = [k for k in sc if k not in fc]
print(sys.argv[2].split('/')[-1], 'functions changed', len(changed), 'added', len(added), 'removed', len(removed), '| constants added', len(cadd), 'changed', len(cchg), 'removed', len(crem), '| total items', len(changed) + len(added) + len(removed) + len(cadd) + len(cchg) + len(crem))
if len(sys.argv) > 3:
    print('removed funcs:', removed); print('changed consts:', cchg); print('removed consts:', crem)
if len(sys.argv) > 4:
    for name in sys.argv[4].split(','):
        k = next((x for x in ff if x.endswith('.' + name) or x == name), None)
        print('  ', name, 'in fork', k is not None, '| equals source', k in sf and ff.get(k) == sf.get(k))
