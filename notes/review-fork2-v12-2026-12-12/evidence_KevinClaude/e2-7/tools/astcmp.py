import ast, sys
def funcs(path):
    tree = ast.parse(open(path).read())
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[(node.name, f.name)] = ast.dump(f, include_attributes=False)
        elif isinstance(node, ast.FunctionDef) and node.col_offset == 0:
            out[('', node.name)] = ast.dump(node, include_attributes=False)
    return out
a, b = funcs(sys.argv[1]), funcs(sys.argv[2])
names = sys.argv[3].split(',')
for key in sorted(set(a) | set(b)):
    if key[1] in names:
        print(key, 'same' if a.get(key) == b.get(key) else ('MISSING' if key not in a or key not in b else 'DIFF'))
diff = [k for k in set(a) & set(b) if a[k] != b[k]]
print('all differing functions:', sorted(diff))
print('only in first:', sorted(set(a) - set(b))[:20]); print('only in second:', sorted(set(b) - set(a))[:20])
