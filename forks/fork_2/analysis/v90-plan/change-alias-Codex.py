"""Verify private type aliases against each source, including disposable combinations."""
from pathlib import Path
from collections import Counter
import ast,dis,hashlib,inspect,json,runpy,sys,types,typing
J=Path(__file__).parent
A=Path('forks/fork_2/analysis')
D=runpy.run_path(str(J/'change-dual-Codex.py'))
R=runpy.run_path(str(A/'v89-plan/record-list-Codex.py'))
PIN='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
EXPECTED={alias:n for _,alias,n in D['TABLE']}
RETURN={alias:old for old,alias,_ in D['TABLE']}
sha=R['sha']
def canonical(v):
    if isinstance(v,types.CodeType):return ('code',v.co_qualname)
    if isinstance(v,tuple):return tuple(map(canonical,v))
    if isinstance(v,str):
        for alias,orig in RETURN.items():v=v.replace(alias,orig)
    return v
def structure(s,t):
    a=ast.parse(s)
    b=ast.parse(t)
    writes=Counter(n.id for n in ast.walk(a)if isinstance(n,ast.Name)and isinstance(n.ctx,(ast.Store,ast.Del)))
    assert writes['_Record']==1 and not any(writes[k]for k in ('set','str','list','frozenset'))
    assert not any(isinstance(n,ast.Name)and n.id in {'exec','eval','globals','locals','vars','get_type_hints','inspect'}
        or isinstance(n,ast.Attribute)and n.attr=='__annotations__'for n in ast.walk(a))
    added={}
    for n in list(b.body):
        if not isinstance(n,ast.Assign)or len(n.targets)!=1:continue
        name=getattr(n.targets[0],'id',None)
        if name in EXPECTED:
            assert name not in added and ast.unparse(n.value)==RETURN[name]
            added[name]=n
            b.body.remove(n)
    assert added.keys()==EXPECTED.keys()
    sites=set()
    fields=[]
    for (fn,k,orig),(gn,j,short)in zip(R['slots'](a),R['slots'](b),strict=True):
        assert fn.name==gn.name and k==j
        found={id(n)for n in ast.walk(short)if isinstance(n,ast.Name)and n.id in EXPECTED}
        if found:
            sites.update(found)
            fields.append((fn.lineno,fn.name,k,ast.unparse(orig),ast.unparse(short)))
    tally=Counter()
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            if n.id in EXPECTED:
                assert isinstance(n.ctx,ast.Load)and id(n)in sites
                tally[n.id]+=1
                return added[n.id].value
            return n
    assert ast.dump(a)==ast.dump(Expand().visit(b))
    assert tally==EXPECTED and len(sites)==sum(EXPECTED.values())
    return fields,{v.lineno for v in added.values()}
def operations(co,skip=()):
    ops,removed=[],[]
    for i in dis.get_instructions(co):
        if i.opname=='EXTENDED_ARG':continue
        assert i.opcode not in dis.hasjabs and i.opcode not in dis.hasjrel
        if i.positions.lineno in skip:removed.append((i.opname,i.argval))
        else:ops.append((i.opname,canonical(i.argval)))
    return ops,removed
def code(a,b,skip):
    orig,_=operations(a)
    edit,ins=operations(b,skip)
    expected=[]
    for kind,key,alias in [('list','_Record','_RR'),('frozenset','str','_FS'),('set','str','_SS')]:
        expected.extend([('LOAD_NAME',kind),('LOAD_NAME',key),('BINARY_SUBSCR',None),('STORE_NAME',alias)])
    assert ins==expected and orig==edit
    combined=hashlib.sha256()
    changed=[]
    for i,(before,after)in enumerate(zip(R['objects'](a),R['objects'](b),strict=True)):
        assert before.co_qualname==after.co_qualname
        if i:
            for field in ('co_code','co_names','co_varnames','co_freevars','co_cellvars','co_flags','co_argcount',
                     'co_posonlyargcount','co_kwonlyargcount','co_nlocals','co_stacksize','co_exceptiontable'):
                assert getattr(before,field)==getattr(after,field),(before.co_qualname,field)
            combined.update(len(before.co_code).to_bytes(4,'big')+before.co_code)
        u,v=before.co_consts,after.co_consts
        assert canonical(u)==canonical(v)
        if any(not isinstance(x,types.CodeType)and x!=y for x,y in zip(u,v,strict=True)):
            changed.append(before.co_qualname)
    return dict(unchanged_nonmodule=i,code_sha256=combined.hexdigest(),module_ops=len(orig),
        added=ins,module_bytes=[len(a.co_code),len(b.co_code)],changed_annotation_constants=changed)
def declarations(a,b,fields):
    # The existing stub imports a module with no external client access.
    p,q=map(R['imported'],(a,b))
    assert vars(p).keys()<=vars(q).keys()and vars(q).keys()-vars(p).keys()==EXPECTED.keys()
    assert q._FS==frozenset[str]and q._SS==set[str]and q._RR==list[p._Record]
    assert p.__all__==q.__all__==['agent_main']
    assert inspect.signature(p.agent_main)==inspect.signature(q.agent_main)
    assert typing.get_type_hints(p.agent_main)==typing.get_type_hints(q.agent_main)
    assert p.agent_main.__annotations__==q.agent_main.__annotations__
    def placeholder():pass
    def resolve(scope,expression):
        placeholder.__annotations__={'return':expression}
        return typing.get_type_hints(placeholder,globalns=scope,localns=scope,include_extras=True)['return']
    checked=[]
    for pos,name,slot,old,new in fields:
        assert canonical(new)==old
        x=resolve(vars(p),old)
        assert repr(x)==repr(resolve(vars(q),new))
        assert x==resolve(dict(vars(p),_SS=q._SS,_RR=q._RR,_FS=q._FS),new)
        checked.append([pos,name,slot,old,new,repr(x)])
    def visible(m):
        out={}
        def add(k,v):
            if isinstance(v,(classmethod,staticmethod)):v=v.__func__
            if isinstance(v,property):v=v.fget
            if inspect.isfunction(v)and v.__module__==m.__name__:
                if any(label in str(v.__annotations__)for label in (*EXPECTED,*RETURN.values())):
                    out[k]=repr(typing.get_type_hints(v))
        for name,value in vars(m).items():
            add(name,value)
            if inspect.isclass(value)and value.__module__==m.__name__:
                for k,v in vars(value).items():add(name+'.'+k,v)
        return out
    left,right=visible(p),visible(q)
    assert left==right
    return dict(declarations=len({r[0]for r in checked}),fields=len(checked),resolved_sha256=sha(json.dumps(checked).encode()),
        visible_functions=sorted(left),signature=str(inspect.signature(p.agent_main)),exports=p.__all__)
def proof(s):
    t=D['patch'](s)
    assert D['restore'](t).encode()==s.encode()and len(s.encode())-len(t.encode())==689
    fields,skip=structure(s,t)
    a,b=(compile(text,'scratch','exec',dont_inherit=True,optimize=0)for text in (s,t))
    return dict(before=sha(s.encode()),after=sha(t.encode()),bytes=[len(s.encode()),len(t.encode())],
        saved=689,exact_reversal=True,ast_equal=True,annotation_loads=EXPECTED,code=code(a,b,skip),
        interface=declarations(a,b,fields))
def main(q,src,check):
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.implementation.name=='cpython'and sys.version_info[:3]==(3,12,15)
    assert sha(src.read_bytes())==PIN
    s=src.read_text()
    trials={'v89':s,'joint':D['restore'](D['joint'](s)),'selected':D['restore'](D['selected'](s))}
    report={}
    for name,value in trials.items():
        result=report[name]=proof(value)
        print(name,result['bytes'],result['code']['unchanged_nonmodule'],result['interface']['fields'],flush=True)
    dest=q/'change-alias-Codex.json'
    if check:assert json.loads(dest.read_bytes())==json.loads(json.dumps(report))
    else:
        q.mkdir(exist_ok=True,parents=True)
        dest.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    main(J if check else Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else A.parent/'agent_v89.py',check)
