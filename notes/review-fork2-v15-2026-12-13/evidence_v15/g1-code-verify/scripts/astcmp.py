import ast, sys
sys.dont_write_bytecode = True
R='/work/_tensor/oro/private/oro/forks/fork_2/'
def defs(path):
    src=open(path).read()
    t=ast.parse(src)
    out={}
    for node in ast.walk(t):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
            pass
    # top-level and class-level
    for n in t.body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            out[n.name]=n
        elif isinstance(n,ast.ClassDef):
            out['class:'+n.name]=None
            for m in n.body:
                if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    out[n.name+'.'+m.name]=m
        elif isinstance(n,ast.Assign):
            for tg in n.targets:
                if isinstance(tg,ast.Name):
                    out['const:'+tg.id]=n
    return out
def dump(n, nodeco=False):
    if n is None: return None
    if nodeco and hasattr(n,'decorator_list'):
        n=ast.fix_missing_locations(n)
        import copy; n=copy.deepcopy(n); n.decorator_list=[]
    return ast.dump(n, annotate_fields=False, include_attributes=False)
v14=defs(R+'agent_v14.py'); v15=defs(R+'agent_v15.py'); s=defs(R+'control/agent_v8.py')
print('only v14:', sorted(set(v14)-set(v15)))
print('only v15:', sorted(set(v15)-set(v14)))
changed=[k for k in v14 if k in v15 and dump(v14[k])!=dump(v15[k])]
print('changed v14->v15:', changed)
for k in changed:
    print(k, 'v15==src:', k in s and dump(v15[k])==dump(s[k]), 'v15==src(nodeco):', k in s and dump(v15[k],True)==dump(s[k],True), 'v14==src:', k in s and dump(v14[k])==dump(s[k]), 'in src:', k in s)
