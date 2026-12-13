"""AST comparison of fork versions (parse only, never import/execute). Classes/methods differing between two files."""
import ast, sys, hashlib
sys.dont_write_bytecode = True
F = '/work/_tensor/oro/private/oro/forks/fork_2/'
def defs(path):
    t = ast.parse(open(path).read())
    out = {}
    for n in t.body:
        if isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{n.name}.{m.name}'] = ast.dump(m)
            out[f'{n.name}.<class-other>'] = ast.dump(ast.Module(body=[m for m in n.body if not isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))], type_ignores=[]))
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[n.name] = ast.dump(n)
        else:
            out.setdefault('<module-other>', '')
            out['<module-other>'] += ast.dump(n)
    return out
pairs = [(a, b) for a, b in (x.split(':') for x in sys.argv[1:])]
for a, b in pairs:
    da, db = defs(F + a), defs(F + b)
    print(f'== {a} -> {b}: only in {a}: {sorted(set(da)-set(db))}; only in {b}: {sorted(set(db)-set(da))}; changed: {sorted(k for k in da if k in db and da[k]!=db[k])}')
