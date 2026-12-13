"""AST comparison of agent_v15.py vs agent_v16.py (parse only, nothing imported or executed)."""
import ast, sys, hashlib
from pathlib import Path
R = Path('/work/_tensor/oro/private/oro/forks/fork_2')
a_src = (R/'agent_v15.py').read_text(); b_src = (R/'agent_v16.py').read_text()
print('sha v15', hashlib.sha256(a_src.encode()).hexdigest()[:8], 'v16', hashlib.sha256(b_src.encode()).hexdigest()[:8], 'agent.py', hashlib.sha256((R/'agent.py').read_bytes()).hexdigest()[:8])
A = ast.parse(a_src); B = ast.parse(b_src)

def defs(tree):
    out = {}
    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = prefix + ch.name
                key = name
                n = 2
                while key in out:
                    key = f'{name}#{n}'; n += 1
                out[key] = ch
                walk(ch, name + '.')
    walk(tree, '')
    return out
da, db = defs(A), defs(B)
print('defs v15', len(da), 'v16', len(db))
print('only in v15:', sorted(set(da) - set(db)))
print('only in v16:', sorted(set(db) - set(da)))
# decorators
dec_changed = []
for k in sorted(set(da) & set(db)):
    x, y = da[k], db[k]
    if isinstance(x, ast.ClassDef):
        continue
    dx = [ast.dump(d) for d in x.decorator_list]; dy = [ast.dump(d) for d in y.decorator_list]
    if dx != dy:
        dec_changed.append((k, [ast.unparse(d) for d in x.decorator_list], [ast.unparse(d) for d in y.decorator_list]))
print('decorator lists changed:', dec_changed)
# body changes (function-level, excluding nested defs counted separately)
changed = []
for k in sorted(set(da) & set(db)):
    x, y = da[k], db[k]
    if isinstance(x, ast.ClassDef):
        # compare class body minus methods
        bx = [ast.dump(s) for s in x.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        by = [ast.dump(s) for s in y.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        if bx != by: changed.append(k + ' (class non-def body)')
        mx = [s.name for s in x.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        my = [s.name for s in y.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        mxx = [m for m in mx if m in my]
        if mxx != my: changed.append(k + ' (method order)')
        continue
    if ast.dump(x) != ast.dump(y):
        changed.append(k)
print('functions with changed AST:', changed)
# module-level non-def statements
ma = [ast.dump(s) for s in A.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
mb = [ast.dump(s) for s in B.body if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
print('module-level non-def statements equal:', ma == mb, len(ma), len(mb))
# detail changed functions statement-level
import difflib
for k in changed:
    if '(' in k: continue
    x = ast.unparse(da[k]).splitlines(); y = ast.unparse(db[k]).splitlines()
    print(f'--- {k} (lineno v15 {da[k].lineno}, v16 {db[k].lineno})')
    for l in difflib.unified_diff(x, y, lineterm='', n=1):
        print('   ', l)
# whole-module AST equality after removing pick_swap from v15 and applying the two edits
class Strip(ast.NodeTransformer):
    def visit_ClassDef(self, node):
        node.body = [s for s in node.body if not (isinstance(s, ast.FunctionDef) and s.name == 'pick_swap')]
        self.generic_visit(node); return node
A2 = Strip().visit(ast.parse(a_src))
print('v15 minus pick_swap == v16 (AST, other than the two edits)?')
d1 = ast.unparse(A2).splitlines(); d2 = ast.unparse(B).splitlines()
diff = list(difflib.unified_diff(d1, d2, lineterm='', n=0))
print('\n'.join(diff))
