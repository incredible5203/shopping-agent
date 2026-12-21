"""Index source sites, receiver ownership and compiled variable accesses. Offline CPython 3.12."""
from pathlib import Path
from collections import defaultdict,Counter
from hashlib import sha256
from types import CodeType
import ast,dis,sys,json,lzma,runpy
J=Path(__file__).resolve().parent
F=J.parent.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
digest=lambda b:sha256(b).hexdigest()
MUT=set('add append appendleft clear discard difference_update extend insert intersection_update pop popitem remove reverse setdefault sort symmetric_difference_update update'.split())
areas={'Runtime':'execution, tools and cost','Request':'requirements and spending','Interview':'questions and buyer authority',
'CartGate':'approval and disclosure','CartLines':'physical lines and writes','CartFit':'coverage and compatibility',
'CartCheck':'verification and review','CartFill':'cart preparation','Ending':'payment, refusal and recovery',
'Chains':'linked requirements','Follow':'dependent searches','Loom':'planning and tool dispatch','Item':'requested product',
'_EnvLane':'environment calls','_Limits':'resource limits','_Call':'model calls','_ModelLane':'model scheduling','_Ticket':'model scheduling'}
def feature(cls):
    for prefix,label in [('Catalog','catalog and observation'),('Search','discovery and ranking'),('Cart','cart coordination')]:
        if cls.startswith(prefix):return areas.get(cls,label)
    return areas.get(cls,'module and helpers'if not cls else 'support objects')
def classes(tree):
    defs={n.name:n for n in tree.body if isinstance(n,ast.ClassDef)}
    bases={k:[a.id for a in n.bases if isinstance(a,ast.Name)and a.id in defs]for k,n in defs.items()}
    def order(k):
        seqs=[order(c)for c in bases[k]]+[bases[k][:]]
        result=[k]
        while any(seqs):
            x=next(s[0]for s in seqs if s and not any(s[0]in v[1:]for v in seqs))
            result.append(x)
            for s in seqs:
                if s and s[0]==x:s.pop(0)
        return result
    return defs,{k:order(k) for k in bases}
def bytecode(raw):
    scopes={}
    def walk(co):
        key=co.co_qualname+'@'+str(co.co_firstlineno)
        while key in scopes:key+='+'
        n=co.co_argcount+co.co_kwonlyargcount+bool(co.co_flags&4)+bool(co.co_flags&8)
        names=defaultdict(list)
        for arg in co.co_varnames[:n]:names[arg].append([co.co_firstlineno,-1,'parameter'])
        for it in dis.get_instructions(co):
            if it.opcode in dis.haslocal+dis.hasfree or it.opname in ('LOAD_GLOBAL','STORE_GLOBAL','DELETE_GLOBAL','LOAD_NAME','STORE_NAME','DELETE_NAME'):
                if isinstance(it.argval,str):
                    names[it.argval].append([it.positions.lineno or co.co_firstlineno,it.positions.col_offset,it.opname])
        scopes[key]=dict(end=max((n for _,_,n in co.co_lines()if n),default=co.co_firstlineno),
            locals=list(co.co_varnames),captured=list(co.co_cellvars),outer=list(co.co_freevars),names=names)
        for v in co.co_consts:
            if isinstance(v,CodeType):walk(v)
    walk(compile(raw,'agent_v93.py','exec',dont_inherit=True))
    return scopes
def index(raw):
    tree=ast.parse(raw)
    defs,mro=classes(tree)
    group={k:('Loom'if k in mro['Loom']else k)for k in defs}
    methods={k:{v.name for v in c.body if isinstance(v,ast.FunctionDef)}for k,c in defs.items()}
    module={n.name for n in tree.body if isinstance(n,ast.FunctionDef)}
    defaults={}
    synonyms={}
    for k,node in defs.items():
        for stmt in node.body:
            if not isinstance(stmt,(ast.Assign,ast.AnnAssign)):continue
            for dest in stmt.targets if isinstance(stmt,ast.Assign)else [stmt.target]:
                for n in ast.walk(dest):
                    if not isinstance(n,ast.Name)or not isinstance(n.ctx,ast.Store):continue
                    if isinstance(stmt.value,ast.Name)and stmt.value.id in methods[k]:
                        synonyms[k,n.id]=k+'.'+stmt.value.id
                    else:defaults[group[k]+'.'+n.id]=[k+'.<body>',n.lineno,n.col_offset,'class-default']

    links={'env':'_EnvLane','limits':'_Limits','models':'_ModelLane'}
    def locate(cls,name):
        return next((synonyms.get((k,name),k+'.'+name)for k in mro.get(cls,[])if name in methods[k]or(k,name)in synonyms),None)
    funcs={'<module>':dict(feature=feature(''),start=1,end=len(raw.splitlines()),owner='')}
    state=defaultdict(list)
    for key,site in defaults.items():state[key].append(site)
    calls=[]
    attr=defaultdict(list)
    aliases=[]
    syntax=defaultdict(list)
    unsupported=[]
    parents={child:node for node in ast.walk(tree)for child in ast.iter_child_nodes(node)}
    def root(n):
        while isinstance(n,(ast.Attribute,ast.Subscript)):
            n=n.value
        return n.id if isinstance(n,ast.Name)else '?'
    def visit(n,cls='',fun='<module>'):
        parent=parents.get(n)
        line=getattr(n,'lineno',0)
        if isinstance(n,ast.ClassDef):
            cls=n.name
            fun=cls+'.<body>'
            funcs[fun]=dict(start=line,end=n.end_lineno,feature=feature(cls),owner=cls)
        if isinstance(n,(ast.FunctionDef,ast.Lambda)):
            name=n.name if isinstance(n,ast.FunctionDef)else '<lambda@%s,%s>'%(line,n.col_offset)
            fun=(cls+'.'if cls else '')+name if fun in ('<module>',cls+'.<body>')else fun+'.<locals>.'+name
            if fun in funcs:fun+='@'+str(line)
            funcs[fun]=dict(feature=feature(cls),owner=cls,start=line,end=n.end_lineno)
        owner=group.get(cls,'')
        if fun in ('_search_map','_part.<locals>.within','_soft.<locals>.wrap.<locals>.guarded'):
            owner='Loom'
        if isinstance(n,ast.FunctionDef):
            for d in n.decorator_list:
                wrapper=d.func if isinstance(d,ast.Call)else d
                if isinstance(wrapper,ast.Name)and wrapper.id in ('_part','_soft'):
                    assert owner=='Loom'
                    target='_part.<locals>.within'if wrapper.id=='_part'else '_soft.<locals>.wrap.<locals>.guarded'
                    calls.append([fun,target,d.lineno,d.col_offset,'execution wrapper'])
        def field(name,action):
            state[owner+'.'+name].append([fun,line,n.col_offset,action])
        def edge(callee,how):
            calls.append([fun,callee,line,n.col_offset,how])
        if isinstance(n,(ast.Name,ast.arg)):
            name=n.id if isinstance(n,ast.Name)else n.arg
            syntax[name].append([fun,line,n.col_offset,type(n.ctx).__name__ if isinstance(n,ast.Name)else 'parameter'])
        if isinstance(n,ast.Attribute):
            attr[n.attr].append([fun,line,n.col_offset,root(n),type(n.ctx).__name__])
            called=isinstance(parent,ast.Call)and parent.func is n
            if isinstance(n.value,ast.Name)and n.value.id=='self':
                fn=locate(owner,n.attr)
                if fn and isinstance(n.ctx,ast.Load):edge(fn,'method'if called else 'reference')
                elif n.attr!='__dict__':
                    op={ast.Store:'write',ast.Load:'read',ast.Del:'delete'}[type(n.ctx)]
                    if isinstance(parent,ast.AugAssign)and parent.target is n:op='update'
                    field(n.attr,op)
                    obj=n
                    while isinstance(p:=parents.get(obj),(ast.Subscript,ast.Attribute))and p.value is obj:
                        if isinstance(p.ctx,(ast.Store,ast.Del)):field(n.attr,'nested-write')
                        if isinstance(p,ast.Attribute)and p.attr in MUT and isinstance(parents[p],ast.Call)and parents[p].func is p:
                            field(n.attr,'mutate:'+p.attr)
                        obj=p
            elif isinstance(n.value,ast.Name)and n.value.id in defs:
                if fn:=locate(n.value.id,n.attr):edge(fn,'class'if called else 'reference')
            elif isinstance(n.value,ast.Attribute)and isinstance(n.value.value,ast.Name)and n.value.value.id=='self'and n.value.attr in links:
                b=links[n.value.attr]
                if fn:=locate(b,n.attr):edge(fn,'component'if called else 'reference')
                else:state[b+'.'+n.attr].append([fun,line,n.col_offset,'component-read'if isinstance(n.ctx,ast.Load)else'component-write'])
            elif isinstance(n.value,ast.Name)and n.value.id=='episode'and fun=='agent_main':
                if fn:=locate('Loom',n.attr):edge(fn,'entry reference')
        if isinstance(n,ast.Call)and isinstance(n.func,ast.Name):
            name=n.func.id
            if name in module:edge(name,'module')
            if name in defs and (fn:=locate(name,'__init__')):edge(fn,'construct')
            if name in ('getattr','setattr','hasattr','delattr')and len(n.args)>=2 and isinstance(n.args[0],ast.Name)and n.args[0].id=='self':
                key=n.args[1]
                if not isinstance(key,ast.Constant):unsupported.append([fun,line,name])
                elif fn:=locate(owner,key.value):edge(fn,'reflective')
                else:field(key.value,dict(getattr='optional-read',hasattr='test',setattr='write',delattr='delete')[name])
        if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Attribute):
            obj=n.func.value
            if obj.attr=='__dict__'and root(obj)=='self'and n.args and isinstance(n.args[0],ast.Constant):
                field(n.args[0].value,'mutate:setdefault'if n.func.attr=='setdefault'else'optional-read')
                if n.func.attr=='setdefault'and isinstance(parent,ast.Assign):
                    field(n.args[0].value,'read')
                    for t in parent.targets:aliases.append([fun,line,ast.unparse(t),'self.'+n.args[0].value])
        if isinstance(n,ast.For)and isinstance(n.iter,ast.Tuple)and isinstance(n.target,ast.Name):
            for x in ast.walk(n):
                if isinstance(x,ast.Call)and isinstance(x.func,ast.Attribute)and isinstance(x.func.value,ast.Name)and x.func.value.id==n.target.id:
                    for part in n.iter.elts:
                        if isinstance(part,ast.Name)and (target:=locate(part.id,x.func.attr)):edge(target,'initializer loop')
        if isinstance(n,(ast.Assign,ast.AnnAssign,ast.NamedExpr)):
            targets=n.targets if isinstance(n,ast.Assign)else[n.target]
            value=n.value
            if isinstance(value,ast.Attribute)and root(value)=='self':
                for t in targets:
                    if isinstance(t,(ast.Name,ast.Attribute)):aliases.append([fun,line,ast.unparse(t),ast.unparse(value)])
        for c in ast.iter_child_nodes(n):visit(c,cls,fun)
    visit(tree)
    assert all(not k.startswith('.')for k in state)
    for fn,line,var,expr in aliases:
        if var.startswith('self.')or expr.count('.')!=1 or '['in expr:continue
        field='Loom.'+expr.split('.')[1]
        if field not in state:continue
        end=min([l for f,l,c,op in syntax[var]if f==fn and l>line and op!='Load']or[funcs[fn]['end']+1])
        for node in ast.walk(tree):
            if not isinstance(node,ast.Name)or node.id!=var or not line<node.lineno<end:continue
            if not any(f==fn and l==node.lineno and c==node.col_offset for f,l,c,op in syntax[var]):continue
            obj=node
            while isinstance(p:=parents.get(obj),(ast.Subscript,ast.Attribute))and p.value is obj:
                if isinstance(p.ctx,(ast.Store,ast.Del))or isinstance(p,ast.Attribute)and p.attr in MUT and isinstance(parents[p],ast.Call)and parents[p].func is p:
                    state[field].append([fn,node.lineno,node.col_offset,'alias-mutation:'+var])
                obj=p
    code=bytecode(raw)
    assert sum(map(len,syntax.values()))==sum(isinstance(n,(ast.Name,ast.arg))for n in ast.walk(tree))
    assert sum(map(len,attr.values()))==sum(isinstance(n,ast.Attribute)for n in ast.walk(tree))
    assert all(dest in funcs for _,dest,*_ in calls)
    return dict(source=digest(raw.encode()),mro=mro,functions=funcs,fields=state,attributes=attr,syntax=syntax,code=code,
                edges=calls,aliases=aliases,unresolved=unsupported,method_aliases={k+'.'+a:v for (k,a),v in synonyms.items()})
def writes(op):
    return op in ('class-default','write','update','nested-write','delete','component-write')or op.startswith(('mutate:','alias-mutation:'))
def classify(g):
    out={}
    for k,events in g['fields'].items():
        w={f for f,l,c,op in events if writes(op)}
        r={f for f,l,c,op in events if not writes(op)or op=='update'}
        s={g['functions'][f]['feature']for f in w|r}
        out[k]=dict(writers=sorted(w),readers=sorted(r),features=sorted(s),sites=len(events))
    return out
def metrics(g):
    fields=classify(g)
    loom={k:v for k,v in fields.items()if k.startswith('Loom.')}
    return dict(source=g['source'],classes=len(g['mro']),functions=sum(not k.endswith('.<body>')and k!='<module>'and '<lambda@'not in k for k in g['functions']),
        lambda_scopes=sum('<lambda@'in k for k in g['functions']),fields=len(fields),loom=len(loom),field_sites=sum(len(a)for a in g['fields'].values()),
        multi_writer=sum(len(v['writers'])>=2 for v in loom.values()),cross_area=sum(len(v['features'])>=2 for v in loom.values()),
        sites=sum(map(len,g['syntax'].values())),attribute_sites=sum(map(len,g['attributes'].values())),bytecode_scopes=len(g['code']),
        local_slots=sum(len(s['locals'])for s in g['code'].values()),name_slots=sum(len(s['names'])for s in g['code'].values()),
        checked_reads=sum(t[2]=='LOAD_FAST_CHECK'for r in g['code'].values()for sites in r['names'].values()for t in sites),
        calls=len(g['edges']),aliases=len(g['aliases']),unresolved=g['unresolved'],
        top=sorted(loom,key=lambda k:(-len(loom[k]['writers']),-len(loom[k]['readers']),k))[:25])
def read():return json.loads(lzma.decompress((J/'graph-Codex.json.xz').read_bytes()))
def query(key):
    g=read()
    names=classify(g)
    if 'Loom.'+key in names:key='Loom.'+key
    if key in names:
        return dict(summary=names[key],sites=g['fields'][key],callers=sorted({a for a,b,*_ in g['edges']if b in names[key]['readers']+names[key]['writers']}))
    if key in g['functions']:
        return dict(g['functions'][key],fields={k:[r[1:]for r in rows if r[0]==key]for k,rows in g['fields'].items()if any(r[0]==key for r in rows)},
            calls=[r for r in g['edges']if key in r[:2]],variables={k:v for k,v in g['code'].items()if k.split('@')[0]==key})
    return dict(sites=g['syntax'].get(key,[]),attributes=g['attributes'].get(key,[]),
                compiled={k:s['names'][key]for k,s in g['code'].items()if key in s['names']})
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.version_info[:2]==(3,12)
    if len(sys.argv)>1 and sys.argv[1]!='--check':print(json.dumps(query(sys.argv[1]),indent=1))
    else:
        g=index(T['base'])
        raw=pack(g)
        summary=dict(metrics(g),sha256=digest(raw))
        f=J/'graph-Codex.json'
        if len(sys.argv)>1:
            assert read()==g and json.loads(f.read_bytes())==summary
        else:
            f.with_suffix('.json.xz').write_bytes(lzma.compress(raw,preset=4))
            f.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
        print(summary)
