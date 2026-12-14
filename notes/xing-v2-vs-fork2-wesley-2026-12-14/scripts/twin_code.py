"""How much of a source is held twice: functions and methods that equal a twin once the twin's name prefix is
set aside. In XING v2 the interview engine (class KmAsk, helpers _km_*, constants KM_*) came from another agent
and repeats much of the episode class (Cairn, helpers without the prefix). A unit counts as a twin when its syntax
tree equals the other's after '_km_' is read as '_', 'KM_' as '' and the class names as one name.

usage: python3 -I -B twin_code.py SOURCE [--list]
"""
import ast
import re
import sys

src = open(sys.argv[1], encoding='utf-8').read()
lines = src.split('\n')
tree = ast.parse(src)
size = lambda n: sum(len(l.encode()) + 1 for l in lines[n.lineno - 1:n.end_lineno])


class Norm(ast.NodeTransformer):
    def visit_Name(self, node):
        node.id = re.sub(r'^KM_', '', re.sub(r'^_km_', '_', node.id))
        if node.id in ('KmAsk', 'Cairn', 'KM_Item', 'Item'):
            node.id = 'CLS'
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            node.value = node.value.replace("KEN's", 'X').replace('KEN', 'X').replace('Cairn', 'X')
        return node


def key(fn):
    copy = ast.parse(ast.unparse(fn)).body[0]
    copy.name = re.sub(r'^_km_', '_', copy.name)
    if copy.body and isinstance(copy.body[0], ast.Expr) and isinstance(getattr(copy.body[0], 'value', None), ast.Constant) and isinstance(copy.body[0].value.value, str):
        copy.body = copy.body[1:] or [ast.Pass()]
    return ast.dump(Norm().visit(copy), include_attributes=False)


top = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
cls = {c.name: {m.name: m for m in c.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))} for c in tree.body if isinstance(c, ast.ClassDef)}
same, differ, alone = [], [], []
for name, fn in top.items():
    if not name.startswith('_km_'):
        continue
    twin = top.get('_' + name[4:])
    if twin is None:
        alone.append((name, size(fn)))
    elif key(fn) == key(twin):
        same.append((name, size(fn)))
    else:
        differ.append((name, size(fn)))
print(f"module level: _km_ helpers {len(same) + len(differ) + len(alone)}; equal to their twin {len(same)} ({sum(s for _, s in same)} bytes); "
      f"twin differs {len(differ)} ({sum(s for _, s in differ)} bytes); no twin {len(alone)} ({sum(s for _, s in alone)} bytes)")
if 'KmAsk' in cls and 'Cairn' in cls:
    s2, d2, a2 = [], [], []
    for name, fn in cls['KmAsk'].items():
        twin = cls['Cairn'].get(name)
        if twin is None:
            a2.append((name, size(fn)))
        elif key(fn) == key(twin):
            s2.append((name, size(fn)))
        else:
            d2.append((name, size(fn)))
    print(f"KmAsk methods {len(cls['KmAsk'])}; equal to Cairn's method of the same name {len(s2)} ({sum(s for _, s in s2)} bytes); "
          f"same name, different body {len(d2)} ({sum(s for _, s in d2)} bytes); KmAsk only {len(a2)} ({sum(s for _, s in a2)} bytes)")
    if '--list' in sys.argv:
        print('   same name, different body (largest first):', sorted(d2, key=lambda x: -x[1])[:40])
        print('   KmAsk only:', sorted(a2, key=lambda x: -x[1])[:40])
consts = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)]
byname = {n.targets[0].id: n for n in consts}
ks = [(n, byname[n]) for n in byname if n.startswith('KM_')]
eq = [(n, size(v)) for n, v in ks if n[3:] in byname and ast.dump(Norm().visit(ast.parse(ast.unparse(v.value)))) == ast.dump(Norm().visit(ast.parse(ast.unparse(byname[n[3:]].value))))]
print(f"KM_ constants {len(ks)} ({sum(size(v) for _, v in ks)} bytes); equal to the constant without the prefix {len(eq)} ({sum(s for _, s in eq)} bytes)")
