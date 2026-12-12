import ast, sys, hashlib
base='/work/_tensor/oro/private/oro/forks/fork_2/'
files={'src':base+'control/agent_v8.py'}
for v in ['v0','v1','v2','v8','v12']:
    files[v]=base+'agent_%s.py'%v
def funcs(path):
    tree=ast.parse(open(path).read())
    out={}
    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch,(ast.FunctionDef,ast.AsyncFunctionDef)):
                name=prefix+ch.name
                out[name]=hashlib.sha256(ast.dump(ch, include_attributes=False).encode()).hexdigest()[:6]
                walk(ch, name+'.')
            elif isinstance(ch, ast.ClassDef):
                walk(ch, ch.name+'.')
    walk(tree,'')
    return out
F={k:funcs(v) for k,v in files.items()}
for n in sys.argv[1:]:
    print(n.ljust(30),' '.join(f"{k}:{F[k].get(n,'-')}" for k in files))
