"""Text-level (AST) comparison of named module functions between two files. Parses only; executes nothing."""
import ast, sys
def defs(path):
    tree = ast.parse(open(path).read())
    out = {}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            out[n.name] = ast.dump(n, include_attributes=False)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name): out['=' + t.name if hasattr(t,'name') else '=' + t.id] = ast.dump(n.value)
        elif isinstance(n, ast.ClassDef):
            for f in n.body:
                if isinstance(f, ast.FunctionDef):
                    out[n.name + '.' + f.name] = ast.dump(f, include_attributes=False)
    return out
a, b = defs(sys.argv[1]), defs(sys.argv[2])
for name in sys.argv[3:]:
    ka = [k for k in a if k == name or k.endswith('.' + name)]
    kb = [k for k in b if k == name or k.endswith('.' + name)]
    if not ka or not kb:
        print(f'{name}: in first {ka}, in second {kb}')
        continue
    print(f'{name}: {"SAME" if a[ka[0]] == b[kb[0]] else "DIFFERENT"} ({ka[0]} vs {kb[0]})')
