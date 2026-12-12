"""Unified diff of named functions' raw source (read as TEXT) between A and B. No execution."""
import ast, sys, difflib, textwrap

def defs(path):
    text = open(path).read(); tree = ast.parse(text); lines = text.splitlines(True)
    res = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            s = (n.decorator_list[0].lineno if n.decorator_list else n.lineno) - 1
            res.setdefault(n.name, []).append((n.lineno, lines[s:n.end_lineno]))
    return res

A, B = defs(sys.argv[1]), defs(sys.argv[2])
for name in sys.argv[3:]:
    for (la, sa), (lb, sb) in zip(A.get(name, []), B.get(name, [])):
        print(f'##### {name}  A:{la}  B:{lb}')
        sys.stdout.writelines(difflib.unified_diff(sa, sb, f'A:{name}', f'B:{name}', n=1))
        print()
