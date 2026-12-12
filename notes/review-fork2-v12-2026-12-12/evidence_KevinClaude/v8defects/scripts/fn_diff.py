"""Compare function bodies (AST-normalised) between two agent files read as TEXT (no execution).
Usage: python3 -I fn_diff.py A.py B.py [names...]"""
import ast, sys

def funcs(path):
    tree = ast.parse(open(path).read())
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.setdefault(f.name, []).append((node.name, ast.dump(f, annotate_fields=False, include_attributes=False), f.lineno))
        elif isinstance(node, ast.Module):
            for f in node.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.setdefault(f.name, []).append(('<module>', ast.dump(f, annotate_fields=False, include_attributes=False), f.lineno))
    return out

a, b = funcs(sys.argv[1]), funcs(sys.argv[2])
names = sys.argv[3:]
if names:
    for n in names:
        fa, fb = a.get(n), b.get(n)
        if not fa and not fb:
            print(f'{n}: absent in both')
        elif not fa:
            print(f'{n}: only in B (line {fb[0][2]})')
        elif not fb:
            print(f'{n}: only in A (line {fa[0][2]})')
        else:
            same = [x[1] for x in fa] == [x[1] for x in fb]
            print(f'{n}: {"same" if same else "DIFFERENT"} (A line {fa[0][2]}, B line {fb[0][2]})')
else:
    onlyb = sorted(set(b) - set(a)); onlya = sorted(set(a) - set(b))
    diff = sorted(n for n in set(a) & set(b) if [x[1] for x in a[n]] != [x[1] for x in b[n]])
    print('only in B', len(onlyb)); print(' '.join(onlyb))
    print('only in A', len(onlya)); print(' '.join(onlya))
    print('different', len(diff)); print(' '.join(diff))
