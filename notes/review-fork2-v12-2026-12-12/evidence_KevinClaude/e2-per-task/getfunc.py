import ast, sys
path, name = sys.argv[1], sys.argv[2]
src = open(path).read()
tree = ast.parse(src)
lines = src.splitlines()
for node in ast.walk(tree):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
        start = node.lineno - (len(node.decorator_list))
        print(f'# {path}:{node.lineno}-{node.end_lineno}')
        print('\n'.join(lines[start-1:node.end_lineno]))
