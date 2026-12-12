import ast, sys, hashlib
base='/work/_tensor/oro/private/oro/forks/fork_2/'
vs=['v%d'%i for i in range(0,13)]
files={'src':base+'control/agent_v8.py'}
files.update({v:base+'agent_%s.py'%v.replace('v','v') for v in vs})
files={k:(base+'control/agent_v8.py' if k=='src' else base+'agent_%s.py'%k) for k in ['src']+vs}
def funcs(path):
    src=open(path).read()
    tree=ast.parse(src)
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
    print(n.ljust(28),' '.join(f"{k}:{F[k].get(n,'-')}" for k in files))
