"""Outline of a Python source: top-level names, classes with method counts, sizes. Parses only; never imports."""
import ast, sys, hashlib
p = sys.argv[1]
src = open(p, encoding='utf-8').read()
t = ast.parse(src)
lines = src.count('\n') + 1
print(p, 'bytes', len(src.encode()), 'lines', lines, 'sha256', hashlib.sha256(src.encode()).hexdigest()[:16])
print('module docstring:', (ast.get_docstring(t) or '')[:600].replace('\n', ' | '))
imports = []
for n in t.body:
    if isinstance(n, (ast.Import, ast.ImportFrom)):
        imports.append(ast.unparse(n))
print('imports:', imports)
funcs = [n for n in t.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
classes = [n for n in t.body if isinstance(n, ast.ClassDef)]
assigns = [n for n in t.body if isinstance(n, (ast.Assign, ast.AnnAssign))]
print('top-level: functions', len(funcs), 'classes', len(classes), 'assignments', len(assigns), 'other', len(t.body) - len(funcs) - len(classes) - len(assigns) - len(imports))
for c in classes:
    ms = [m for m in c.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    print(f"class {c.name}({', '.join(ast.unparse(b) for b in c.bases)}) lines {c.lineno}-{c.end_lineno} methods {len(ms)} doc: {(ast.get_docstring(c) or '')[:100]!r}")
big = sorted(funcs, key=lambda f: f.end_lineno - f.lineno, reverse=True)[:25]
print('largest top-level functions:', [(f.name, f.end_lineno - f.lineno + 1) for f in big])
