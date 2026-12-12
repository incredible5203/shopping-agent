import ast, sys, difflib
def funcs(path):
    src = open(path).read(); tree = ast.parse(src); out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef,)):
            out.setdefault(node.name, ast.get_source_segment(src, node))
    return out
a = funcs(sys.argv[1]); b = funcs(sys.argv[2])
for name in sys.argv[3:]:
    sa, sb = a.get(name, ''), b.get(name, '')
    if sa == sb: print('==', name, 'identical'); continue
    print('==', name, 'DIFFERS')
    for l in difflib.unified_diff(sa.splitlines(), sb.splitlines(), lineterm='', n=1): print(l)
