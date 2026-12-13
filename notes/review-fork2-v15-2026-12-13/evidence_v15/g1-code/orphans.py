# Finds names (module constants, functions/methods, attributes) whose read count fell to zero from v14 to v15.
import ast, sys, collections
sys.dont_write_bytecode = True
F2='/work/_tensor/oro/private/oro/forks/fork_2/'
def scan(path):
    t=ast.parse(open(path).read())
    loads=collections.Counter(); attrs=collections.Counter(); strs=collections.Counter(); defs=set(); consts=set(); attr_store=collections.Counter()
    for n in ast.walk(t):
        if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load): loads[n.id]+=1
        elif isinstance(n,ast.Attribute):
            if isinstance(n.ctx,ast.Load): attrs[n.attr]+=1
            else: attr_store[n.attr]+=1
        elif isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.isidentifier(): strs[n.value]+=1
        elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): defs.add(n.name)
    for n in t.body:
        if isinstance(n,ast.Assign):
            for tg in n.targets:
                if isinstance(tg,ast.Name): consts.add(tg.id)
    return loads,attrs,strs,defs,consts,attr_store
L4,A4,S4,D4,C4,AS4=scan(F2+'agent_v14.py'); L5,A5,S5,D5,C5,AS5=scan(F2+'agent_v15.py')
print('module consts with 0 loads in v15 (and >0 in v14):', [c for c in C5 if L5[c]==0 and L4[c]>0])
print('module consts with 0 loads in v15 overall:', sorted(c for c in C5 if L5[c]==0))
print('functions/methods defined in v15 never named (load/attr/str) in v15 but named in v14:',
      [d for d in D5 if L5[d]+A5[d]+S5[d]==0 and L4[d]+A4[d]+S4[d]>0])
print('attributes stored in v15 but never loaded in v15, loaded in v14:', [a for a in AS5 if A5[a]==0 and A4[a]>0])
print('attribute/name load counts that dropped:')
for k in sorted(set(A4)|set(L4)):
    a4=A4[k]+L4[k]; a5=A5[k]+L5[k]
    if a5<a4: print(f'   {k}: {a4} -> {a5}')
