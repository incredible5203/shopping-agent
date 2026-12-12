import ast, sys, hashlib
base='/work/_tensor/oro/private/oro/forks/fork_2/'
files={'src':base+'control/agent_v8.py','v0':base+'agent_v0.py','v8':base+'agent_v8.py','v12':base+'agent_v12.py'}
def funcs(path):
    src=open(path).read()
    tree=ast.parse(src)
    out={}
    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch,(ast.FunctionDef,ast.AsyncFunctionDef)):
                name=prefix+ch.name
                out[name]=(ast.dump(ch, include_attributes=False), ch.lineno, ch.end_lineno)
                walk(ch, name+'.')
            elif isinstance(ch, ast.ClassDef):
                walk(ch, ch.name+'.')
    walk(tree,'')
    return out
F={k:funcs(v) for k,v in files.items()}
names=sys.argv[1:]
for n in names:
    row=[]
    for k in files:
        f=F[k].get(n)
        row.append(f"{k}:{'-' if f is None else hashlib.sha256(f[0].encode()).hexdigest()[:6]+'@'+str(f[1])+'-'+str(f[2])}")
    print(n.ljust(34),' '.join(row))
