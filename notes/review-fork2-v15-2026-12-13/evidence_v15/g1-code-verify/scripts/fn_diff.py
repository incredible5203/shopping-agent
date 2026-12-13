import ast, sys, difflib
sys.dont_write_bytecode = True
R='/work/_tensor/oro/private/oro/forks/fork_2/'
def get(path, cls, fn):
    src=open(path).read(); t=ast.parse(src)
    for n in t.body:
        if isinstance(n,ast.ClassDef) and n.name==cls:
            for m in n.body:
                if isinstance(m,ast.FunctionDef) and m.name==fn:
                    return ast.unparse(m).splitlines(), m.lineno
for cls,fn in [('Loom','call_reply'),('CartGate','gate'),('Loom','turns')]:
    a,la=get(R+'control/agent_v8.py',cls,fn); b,lb=get(R+'agent_v15.py',cls,fn)
    print(f'===== {cls}.{fn} src@{la} v15@{lb}')
    for l in difflib.unified_diff(a,b,'src','v15',n=0,lineterm=''): print(l[:260])
