import ast, sys
REPO = '/work/_tensor/oro/private/oro'
def funcs(path, cls='Interview'):
    tree = ast.parse(open(path).read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for f in node.body:
                if isinstance(f, ast.FunctionDef):
                    out[f.name] = (ast.dump(f), f.lineno, f.end_lineno)
    return out
a = funcs(f'{REPO}/forks/fork_2/control/agent_v8.py')
b = funcs(f'{REPO}/forks/fork_2/agent_v12.py')
print('only in source:', sorted(set(a) - set(b)))
print('only in v12:', sorted(set(b) - set(a)))
for name in sorted(set(a) & set(b)):
    if a[name][0] != b[name][0]:
        print('differs:', name, 'src', a[name][1:], 'v12', b[name][1:])
