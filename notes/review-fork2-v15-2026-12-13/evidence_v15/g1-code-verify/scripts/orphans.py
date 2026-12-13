import ast, sys, re, collections
sys.dont_write_bytecode = True
R='/work/_tensor/oro/private/oro/forks/fork_2/'
def refs(path):
    src=open(path).read(); t=ast.parse(src)
    defs=set(); used=collections.Counter(); consts=set(); attrs_set=set()
    for n in ast.walk(t):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)): defs.add(n.name)
        elif isinstance(n,ast.Attribute):
            used[n.attr]+=1
            if isinstance(n.ctx,ast.Store): attrs_set.add(n.attr)
        elif isinstance(n,ast.Name): used[n.id]+=1
        elif isinstance(n,ast.Constant) and isinstance(n.value,str) and re.fullmatch(r'[A-Za-z_]\w*', n.value): used[n.value]+=1
    for n in t.body:
        if isinstance(n,ast.Assign):
            for tg in n.targets:
                if isinstance(tg,ast.Name): consts.add(tg.id)
    # attribute reads (Load) only
    reads=collections.Counter()
    for n in ast.walk(t):
        if isinstance(n,ast.Attribute) and isinstance(n.ctx,ast.Load): reads[n.attr]+=1
    return defs, used, consts, attrs_set, reads
d14,u14,c14,a14,r14=refs(R+'agent_v14.py'); d15,u15,c15,a15,r15=refs(R+'agent_v15.py')
print('functions/classes whose uses fell to 0 in v15 (defined in v15):', sorted(n for n in d15 if u15[n]==0 and u14[n]>0))
print('module constants whose uses fell to 0 (still defined):', sorted(n for n in c15 if u15[n]==0 and u14[n]>0))
print('stored attributes with no remaining read in v15 but read in v14:', sorted(n for n in a15 if r15[n]==0 and r14[n]>0))
# use counts drop for helpers
drop={n:(u14[n],u15[n]) for n in set(u14)|set(u15) if u14[n]!=u15[n]}
print('names with changed use counts:', sorted(drop.items(), key=lambda x: x[0]))
