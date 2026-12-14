"""Names an agent reads that nothing in the file binds, and attributes of self it reads that nothing assigns or
defines (an independent check of the removals F0 and F3; written apart from Wesley's static check).

A name counts as bound if it is defined, imported, assigned, an argument, a loop or with target, an exception or
comprehension target, or a builtin, anywhere in the file. An attribute counts as defined if some class defines a
method or class attribute of that name, or any statement assigns obj.NAME, or a string NAME is set through
__dict__ or setattr. The result is printed for each file named.

usage: python3 -I -B unbound_names_kevin.py AGENT [AGENT ...]
"""
import ast
import builtins
import sys

for path in sys.argv[1:]:
    tree = ast.parse(open(path, encoding='utf-8').read())
    bound, loads = set(dir(builtins)) | {'__file__', '__name__'}, set()
    attrs_def, attrs_read = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
        elif isinstance(n, ast.Import):
            bound.update(a.asname or a.name.split('.')[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            bound.update(a.asname or a.name for a in n.names)
        elif isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, ast.Name):
            (loads if isinstance(n.ctx, ast.Load) else bound).add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            bound.add(n.name)
        elif isinstance(n, ast.Global) or isinstance(n, ast.Nonlocal):
            pass
        if isinstance(n, ast.ClassDef):
            for b in n.body:
                if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    attrs_def.add(b.name)
                elif isinstance(b, (ast.Assign, ast.AnnAssign)):
                    for t in (b.targets if isinstance(b, ast.Assign) else [b.target]):
                        if isinstance(t, ast.Name):
                            attrs_def.add(t.id)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'self':
            (attrs_read if isinstance(n.ctx, ast.Load) else attrs_def).add(n.attr)
        if isinstance(n, ast.Attribute) and not isinstance(n.ctx, ast.Load):
            attrs_def.add(n.attr)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier():
            attrs_def.add(n.value)
    unbound = sorted(loads - bound)
    undefined = sorted(attrs_read - attrs_def)
    print(f'{path}: names read and never bound {len(unbound)} {unbound[:20]}; self attributes read and never defined {len(undefined)} {undefined[:20]}')
