"""Using the reviewer's stage assignment (stage_map.json), recount per-stage presence in v0/v8 with my own docstring-stripped departure test."""
import ast, json, collections
F='/work/_tensor/oro/private/oro/forks/fork_2/'
def items(path):
    t=ast.parse(open(path).read()); out={}
    def strip(n):
        b=n.body
        if b and isinstance(b[0],ast.Expr) and isinstance(getattr(b[0],'value',None),ast.Constant) and isinstance(b[0].value.value,str): n.body=b[1:] or [ast.Pass()]
        return ast.unparse(n)
    for n in t.body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): out[n.name]=strip(n)
        elif isinstance(n,ast.ClassDef):
            for m in n.body:
                if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)): out[n.name+'.'+m.name]=strip(m)
        elif isinstance(n,(ast.Assign,ast.AnnAssign)):
            for x in (n.targets if isinstance(n,ast.Assign) else [n.target]):
                if isinstance(x,ast.Name): out[x.id]=ast.unparse(n.value) if n.value is not None else ''
    return out
src=items(F+'control/agent_v8.py'); V={v:items(F+p) for v,p in [('v0','agent_v0.py'),('v8','agent_v8.py'),('v14','agent.py')]}
dep=lambda v:{k for k in set(src)|set(V[v]) if src.get(k)!=V[v].get(k)}
D={v:dep(v) for v in V}
smap=json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v14wf/root/out/stage_map.json'))
def norm(k): return k.replace('CONST ','')
print('v14 departures', len(D['v14']), ' stage_map keys', len(smap))
print('in v14 but not in map:', sorted(D['v14']-{norm(k) for k in smap})[:20])
print('in map but not v14 departures:', sorted({norm(k) for k in smap}-D['v14'])[:20])
c=collections.defaultdict(lambda:[0,0,0])
for k,(st,_) in smap.items():
    k=norm(k); c[st][0]+=1; c[st][1]+= k in D['v0']; c[st][2]+= k in D['v8']
for st,(n,a,b) in c.items(): print(f'{st:26} items {n:3} v0 {a:3} v8 {b:3}')
print('TOTAL', sum(x[0] for x in c.values()), sum(x[1] for x in c.values()), sum(x[2] for x in c.values()))
g=[norm(k) for k,(st,_) in smap.items() if st=='gates/process steps']
print('gate items:', g)
print('gate items present in source?', [k for k in g if k in src])
