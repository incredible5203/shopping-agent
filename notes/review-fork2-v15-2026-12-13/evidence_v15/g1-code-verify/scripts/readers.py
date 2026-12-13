import ast, sys, copy
sys.dont_write_bytecode = True
R='/work/_tensor/oro/private/oro/forks/fork_2/'
def defs(path):
    t=ast.parse(open(path).read()); out={}
    for n in t.body:
        if isinstance(n,(ast.FunctionDef,)): out[n.name]=n
        elif isinstance(n,ast.ClassDef):
            for m in n.body:
                if isinstance(m,(ast.FunctionDef,)): out[n.name+'.'+m.name]=m
    return out
def d(n):
    n=copy.deepcopy(n); n.decorator_list=[]
    return ast.dump(n,annotate_fields=False,include_attributes=False)
v15=defs(R+'agent_v15.py'); v14=defs(R+'agent_v14.py'); s=defs(R+'control/agent_v8.py')
attrs={'reserve','held','msgs_free','gate_msgs','msg_used','msg_limit','held_questions'}
for k,n in v15.items():
    hits=set()
    for x in ast.walk(n):
        if isinstance(x,ast.Attribute) and x.attr in attrs: hits.add(x.attr)
    if not hits & {'reserve','held','msgs_free'}: continue
    eqs = k in s and d(n)==d(s[k])
    eq14 = k in v14 and d(n)==d(v14[k])
    print(f'{k:40s} {sorted(hits)} src_eq={eqs} v14_eq={eq14} line={n.lineno}')
