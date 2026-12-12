# Character-level diff of a module-level string constant between two sources (ast.parse; no execution).
import ast, sys, difflib
def const(path, name):
    tree = ast.parse(open(path, encoding='utf-8').read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name:
            try:
                return ast.literal_eval(node.value)
            except Exception:
                return ast.unparse(node.value)
    return None
a = const(sys.argv[1], sys.argv[3]); b = const(sys.argv[2], sys.argv[3])
print('LEN', len(a) if a else None, len(b) if b else None)
if isinstance(a, str) and isinstance(b, str):
    # sentence-level diff
    import re
    sa = re.split(r'(?<=[.!?:])\s+|\n', a); sb = re.split(r'(?<=[.!?:])\s+|\n', b)
    for x in difflib.unified_diff(sa, sb, lineterm='', n=0):
        print(x)
else:
    print('A:', a); print('B:', b)
