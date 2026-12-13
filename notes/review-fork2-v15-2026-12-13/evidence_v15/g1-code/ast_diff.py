import ast, sys, hashlib
sys.dont_write_bytecode = True
F2='/work/_tensor/oro/private/oro/forks/fork_2/'
def funcs(path):
    src=open(path).read()
    t=ast.parse(src)
    out={}
    consts={}
    for node in t.body:
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            out[node.name]=ast.dump(node)
        elif isinstance(node,ast.ClassDef):
            for n in node.body:
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    out[node.name+'.'+n.name]=ast.dump(n)
        elif isinstance(node,ast.Assign):
            for tg in node.targets:
                if isinstance(tg,ast.Name):
                    consts[tg.id]=ast.dump(node.value)
    return out,consts
a,ac=funcs(F2+'agent_v14.py'); b,bc=funcs(F2+'agent_v15.py'); s,sc=funcs(F2+'control/agent_v8.py')
print('v14 funcs',len(a),'v15 funcs',len(b),'source funcs',len(s))
print('removed funcs', sorted(set(a)-set(b)))
print('added funcs', sorted(set(b)-set(a)))
ch=[k for k in a if k in b and a[k]!=b[k]]
print('changed funcs', ch)
for k in ch+sorted(set(a)-set(b)):
    print(f'  {k}: in source={k in s}; v14==src={k in s and a[k]==s[k]}; v15==src={k in s and k in b and b[k]==s[k]}')
print('removed consts', sorted(set(ac)-set(bc)), 'added consts', sorted(set(bc)-set(ac)))
print('changed consts', [k for k in ac if k in bc and ac[k]!=bc[k]])
for k in sorted(set(ac)-set(bc)):
    print('  ',k,'in source', k in sc)
