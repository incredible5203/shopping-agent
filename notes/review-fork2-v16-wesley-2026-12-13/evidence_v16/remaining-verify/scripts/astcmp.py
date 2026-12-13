import ast, sys
sys.dont_write_bytecode=True
def funcs(path):
    t=ast.parse(open(path).read())
    out={}
    for node in ast.walk(t):
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f,(ast.FunctionDef,)):
                    body=f.body
                    if body and isinstance(body[0],ast.Expr) and isinstance(getattr(body[0],'value',None),ast.Constant) and isinstance(body[0].value.value,str):
                        body=body[1:]
                    g=ast.FunctionDef(name=f.name,args=f.args,body=body,decorator_list=f.decorator_list,returns=f.returns,type_comment=None,type_params=[])
                    out.setdefault(node.name+'.'+f.name, ast.dump(g, include_attributes=False))
    return out
S=funcs('/work/_tensor/oro/private/oro/forks/fork_2/control/agent_v8.py')
V=funcs(sys.argv[1])
names=sys.argv[2].split(',')
for n in names:
    ks=[k for k in S if k.endswith('.'+n)]; kv=[k for k in V if k.endswith('.'+n)]
    if not ks or not kv: print(n, 'source' if ks else 'NOT IN SOURCE', 'fork' if kv else 'NOT IN FORK'); continue
    print(n, 'AST-identical' if S[ks[0]]==V[kv[0]] else 'DIFFERS')
