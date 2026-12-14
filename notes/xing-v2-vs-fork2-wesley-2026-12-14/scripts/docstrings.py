"""List the docstring of every function or method of a source (parses only)."""
import ast, sys
src = open(sys.argv[1], encoding='utf-8').read()
t = ast.parse(src)
pat = sys.argv[2] if len(sys.argv) > 2 else ''
def walk(prefix, node):
    for n in node.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            d = ast.get_docstring(n)
            name = prefix + n.name
            if d and (not pat or pat in name):
                print(f"{n.lineno:6d} {n.end_lineno - n.lineno + 1:4d} {name}: {d.replace(chr(10), ' ')}")
        elif isinstance(n, ast.ClassDef):
            walk(prefix + n.name + '.', n)
walk('', t)
