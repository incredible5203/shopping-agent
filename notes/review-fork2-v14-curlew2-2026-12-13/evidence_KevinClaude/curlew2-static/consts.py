import ast,sys
t=ast.parse(open(sys.argv[1]).read())
for n in t.body:
    if isinstance(n, ast.Assign):
        v=n.value
        s=None
        if isinstance(v, ast.Constant) and isinstance(v.value,str): s=v.value
        elif isinstance(v, ast.JoinedStr) or isinstance(v, ast.BinOp): s=ast.unparse(v)
        if s and len(s)>200:
            print(n.lineno, n.end_lineno, [ast.unparse(x) for x in n.targets], len(s), repr(s[:160]))
