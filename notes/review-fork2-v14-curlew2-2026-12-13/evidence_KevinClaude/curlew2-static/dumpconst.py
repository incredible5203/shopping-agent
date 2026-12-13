import ast,sys
t=ast.parse(open(sys.argv[1]).read())
want=set(sys.argv[2].split(','))
for n in t.body:
    if isinstance(n, ast.Assign) and any(ast.unparse(x) in want for x in n.targets):
        v=n.value
        try: s=ast.literal_eval(v)
        except Exception: s=ast.unparse(v)
        print("=====", n.lineno, [ast.unparse(x) for x in n.targets]); print(s)
