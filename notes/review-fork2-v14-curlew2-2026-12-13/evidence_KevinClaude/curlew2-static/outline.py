import ast, sys
p = sys.argv[1]
src = open(p).read()
t = ast.parse(src)
def walk(node, prefix="", depth=0):
    for n in ast.iter_child_nodes(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            print(f"{n.lineno:6d}-{n.end_lineno:<6d} {'  '*depth}{type(n).__name__[0]} {prefix}{n.name}")
            if isinstance(n, ast.ClassDef) or depth < 1:
                walk(n, prefix + n.name + ".", depth+1)
walk(t)
