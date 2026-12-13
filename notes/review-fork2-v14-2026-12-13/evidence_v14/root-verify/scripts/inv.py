"""Independent function/constant inventory of fork versions vs the source (parsed as text with ast; nothing executed)."""
import ast, sys, difflib, json
F='/work/_tensor/oro/private/oro/forks/fork_2/'
def items(path):
    t=ast.parse(open(path).read())
    out={}
    def walk(body, pre):
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                out[('func',pre+n.name)]=ast.unparse(n)
            elif isinstance(n,ast.ClassDef):
                walk(n.body, pre+n.name+'.')
                # class-level non-function statements
                rest=[s for s in n.body if not isinstance(s,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
                out[('classbody',pre+n.name)]='\n'.join(ast.unparse(s) for s in rest)
            elif isinstance(n,(ast.Assign,ast.AnnAssign)) and not pre:
                tg=n.targets if isinstance(n,ast.Assign) else [n.target]
                for x in tg:
                    for nm in ([x] if isinstance(x,ast.Name) else getattr(x,'elts',[])):
                        if isinstance(nm,ast.Name): out[('const',nm.id)]=ast.unparse(n)
    walk(t.body,'')
    return out
src=items(F+'control/agent_v8.py')
vers={v:items(F+p) for v,p in [('v0','agent_v0.py'),('v8','agent_v8.py'),('v13','agent_v13.py'),('v14','agent.py')]}
def cmp(a,b):
    ch=[k for k in b if k in a and a[k]!=b[k]]; ad=[k for k in b if k not in a]; rm=[k for k in a if k not in b]
    return ch,ad,rm
def lines(a,b):
    p=m=0
    for l in difflib.unified_diff(a.splitlines(),b.splitlines(),lineterm='',n=0):
        if l.startswith('+') and not l.startswith('+++'): p+=1
        elif l.startswith('-') and not l.startswith('---'): m+=1
    return p,m
res={}
for v,it in vers.items():
    ch,ad,rm=cmp(src,it)
    kinds=lambda L,k:[x for x in L if x[0]==k]
    P=M=0
    for k in ch:
        p,m=lines(src[k],it[k]); P+=p; M+=m
    for k in ad: P+=len(it[k].splitlines())
    for k in rm: M+=len(src[k].splitlines())
    print(v,'func changed/added/removed',len(kinds(ch,'func')),len(kinds(ad,'func')),len(kinds(rm,'func')),
          '| const changed/added/removed',len(kinds(ch,'const')),len(kinds(ad,'const')),len(kinds(rm,'const')),
          '| classbody changed/added/removed',len(kinds(ch,'classbody')),len(kinds(ad,'classbody')),len(kinds(rm,'classbody')),
          f'| lines +{P}/-{M}')
    res[v]={'changed':ch,'added':ad,'removed':rm}
    if v=='v14':
        print('  v14 const changed:',[k[1] for k in kinds(ch,'const')])
        print('  v14 func removed:',[k[1] for k in kinds(rm,'func')])
        print('  v14 classbody changed:',[k[1] for k in kinds(ch,'classbody')], 'added', [k[1] for k in kinds(ad,'classbody')])
# departure sets: item key -> departure present (differs from source)
def dep(v):
    r=res[v]; return set(r['changed'])|set(r['added'])|set(r['removed'])
D={v:dep(v) for v in vers}
print('departure items: ', {v:len(D[v]) for v in D})
print('v14 items not in v8 departures:', sorted(D['v14']-D['v8']))
print('v8 departure items not in v14 (reverted since v8):', sorted(D['v8']-D['v14']))
print('v14 in v0:', len(D['v14']&D['v0']), ' v14 in v8:', len(D['v14']&D['v8']), ' v14 in v13:', len(D['v14']&D['v13']))
print('v13 vs v14 differing items:', [k for k in set(vers['v13'])|set(vers['v14']) if vers['v13'].get(k)!=vers['v14'].get(k)])
# long prompt constants equal?
for nm in ['HEAR','GATE','AUDIT','NOTE','TRAIL','CHECK_POINTS','SENSE','BRIEF','PLAN','CHECK']:
    a=src.get(('const',nm)); b=vers['v14'].get(('const',nm))
    print('  const',nm,'in src',a is not None,'in v14',b is not None,'equal',a==b)
# docstring-only differences and v8->v14 code changes on shared departures
def nodoc(path):
    t=ast.parse(open(path).read()); out={}
    for n in ast.walk(t):
        if isinstance(n,ast.ClassDef):
            for m in n.body:
                if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    b=m.body
                    if b and isinstance(b[0],ast.Expr) and isinstance(getattr(b[0],'value',None),ast.Constant) and isinstance(b[0].value.value,str): m.body=b[1:] or [ast.Pass()]
                    out[n.name+'.'+m.name]=ast.unparse(m)
    for n in t.body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            b=n.body
            if b and isinstance(b[0],ast.Expr) and isinstance(getattr(b[0],'value',None),ast.Constant) and isinstance(b[0].value.value,str): n.body=b[1:] or [ast.Pass()]
            out[n.name]=ast.unparse(n)
    return out
s2=nodoc(F+'control/agent_v8.py'); f2=nodoc(F+'agent.py')
doconly=[k[1] for k in res['v14']['changed'] if k[0]=='func' and s2.get(k[1])==f2.get(k[1])]
print('v14 changed funcs whose difference is docstring-only:', doconly)
shared=D['v14']&D['v8']
same=[k for k in shared if vers['v8'].get(k)==vers['v14'].get(k)]
print('v14 departures also departures in v8:', len(shared), '; identical code in v8 and v14:', len(same), '; code changed after v8:', len(shared)-len(same))
print('  changed after v8:', sorted(k[1] for k in shared if vers['v8'].get(k)!=vers['v14'].get(k)))
s0=D['v14']&D['v0']
print('v14 departures also in v0:', len(s0), '; identical code in v0 and v14:', sum(1 for k in s0 if vers['v0'].get(k)==vers['v14'].get(k)))
