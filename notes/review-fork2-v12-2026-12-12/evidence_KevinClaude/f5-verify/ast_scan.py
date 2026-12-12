import ast
import sys
from collections import Counter

path = sys.argv[1]
src = open(path, encoding='utf-8').read()
tree = ast.parse(src)

parents = {}
for node in ast.walk(tree):
    for child in ast.iter_child_nodes(node):
        parents[child] = node

def enclosing(node):
    cls = fn = None
    p = parents.get(node)
    while p is not None:
        if fn is None and isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = p.name
        if isinstance(p, ast.ClassDef):
            cls = p.name
            break
        p = parents.get(p)
    return cls, fn

print('== Attribute nodes named lane_asked')
for node in ast.walk(tree):
    if isinstance(node, ast.Attribute) and node.attr == 'lane_asked':
        par = parents.get(node)
        use = type(par).__name__
        detail = ''
        if isinstance(par, ast.Attribute):
            detail = 'then .' + par.attr
            gp = parents.get(par)
            if isinstance(gp, ast.Call):
                ggp = parents.get(gp)
                detail += ' (call); call parent=' + type(ggp).__name__
                if isinstance(ggp, ast.Attribute):
                    detail += ' .' + ggp.attr
                    g3 = parents.get(ggp)
                    if isinstance(g3, ast.Call):
                        detail += ' (call); its parent=' + type(parents.get(g3)).__name__
        print(node.lineno, type(node.ctx).__name__, 'parent=' + use, detail, enclosing(node))

print('== Name nodes named lane_asked (local variables)')
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and node.id == 'lane_asked':
        print(node.lineno, type(node.ctx).__name__)

print('== keyword/arg names lane_asked')
for node in ast.walk(tree):
    if isinstance(node, ast.arg) and node.arg == 'lane_asked':
        print('arg', node.lineno)
    if isinstance(node, ast.keyword) and node.arg == 'lane_asked':
        print('kw', node.lineno)

print('== string constants mentioning asked / lane')
for node in ast.walk(tree):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        v = node.value
        if 'lane_asked' in v or v in ('asked', 'lane_', '_asked', 'lane') or v.startswith('lane_'):
            print(node.lineno, repr(v[:80]))

REFLECT = {'getattr', 'setattr', 'hasattr', 'delattr', 'vars', 'dir', 'globals', 'locals', 'eval', 'exec', 'compile',
           '__import__', 'property', 'type', 'object', 'super', 'id'}
print('== reflection-capable builtin names used (Name nodes)')
cnt = Counter()
sites = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and node.id in REFLECT:
        cnt[node.id] += 1
        sites.setdefault(node.id, []).append(node.lineno)
for k, v in sorted(cnt.items()):
    print(k, v, sites[k][:12])

print('== __dict__ attribute uses with their key argument')
for node in ast.walk(tree):
    if isinstance(node, ast.Attribute) and node.attr == '__dict__':
        par = parents.get(node)
        how = type(par).__name__
        key = None
        if isinstance(par, ast.Attribute):
            how = '.' + par.attr
            call = parents.get(par)
            if isinstance(call, ast.Call) and call.args:
                a0 = call.args[0]
                key = repr(a0.value) if isinstance(a0, ast.Constant) else 'NON-CONSTANT ' + ast.dump(a0)[:80]
        print(node.lineno, ast.unparse(node.value), how, 'key=' + str(key), enclosing(node))

print('== getattr calls with their arguments')
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ('getattr', 'setattr', 'hasattr', 'delattr', 'vars'):
        print(node.lineno, ast.unparse(node)[:120])

print('== dunder methods / slots / metaclass / class-level attributes named lane_asked')
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in ('__getattr__', '__setattr__', '__getattribute__', '__init_subclass__',
                                                          '__set_name__', '__getstate__', '__setstate__', '__reduce__',
                                                          '__reduce_ex__', '__copy__', '__deepcopy__', '__eq__', '__hash__',
                                                          '__repr__', '__str__', '__del__'):
        print('dunder', node.name, node.lineno, enclosing(node))
    if isinstance(node, ast.ClassDef):
        for kw in node.keywords:
            print('class keyword', node.name, kw.arg, node.lineno)
        for d in node.decorator_list:
            print('class decorator', node.name, ast.unparse(d), node.lineno)
        for stmt in node.body:
            if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                for t in targets:
                    if isinstance(t, ast.Name) and t.id in ('__slots__', 'lane_asked'):
                        print('class attr', node.name, t.id, stmt.lineno)

print('== methods named settle (all classes)')
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name == 'settle':
        print(node.lineno, enclosing(node))

print('== calls to .settle(')
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'settle':
        print(node.lineno, ast.unparse(node), enclosing(node))

print('== every Attribute access whose attr is computed from a variable via __dict__[x] / __dict__.get(x)')
for node in ast.walk(tree):
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == '__dict__':
        print('subscript', node.lineno, ast.unparse(node)[:100])
