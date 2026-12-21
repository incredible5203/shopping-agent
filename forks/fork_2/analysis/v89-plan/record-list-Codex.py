"""Static and import-only proof for a private list of record annotations on CPython 3.12.15."""
import ast,dis,hashlib,inspect,json,runpy,sys,types,typing
from pathlib import Path
from unittest.mock import patch as replace_modules
J=Path(__file__).parent
F=Path('forks/fork_2')
SOURCE='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'
COMBINED='2563fbee50fe2689fc58e9d356ad6f0caee01021367ccc9c30174eef450ce463'
OLD='list[_Record]'
NEW='_RR'
BASE='_Record=dict[str,Any]\n_Strs=list[str]\n'
LINE=f'{NEW}={OLD}\n'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def patch(s):
    assert s.count(OLD)==40 and NEW not in s and s.count(BASE)==1
    assert OLD not in s.split('def agent_main(')[1]
    return s.replace(OLD,NEW).replace(BASE,BASE+LINE)
def slots(source):
    for fn in ast.walk(source):
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        args=fn.args
        for p in [*args.posonlyargs,*args.args,*args.kwonlyargs,args.vararg,args.kwarg]:
            if p is not None and p.annotation is not None:yield fn,p.arg,p.annotation
        if fn.returns is not None:yield fn,'return',fn.returns
def structure(s,t):
    a=ast.parse(s)
    b=ast.parse(t)
    bindings=[n.id for n in ast.walk(a)if isinstance(n,ast.Name)and isinstance(n.ctx,(ast.Store,ast.Del))]
    assert bindings.count('_Record')==1 and 'list'not in bindings
    assert not any(isinstance(n,ast.Name)and n.id in {'eval','exec','globals','locals','vars','get_type_hints','inspect'}
        or isinstance(n,ast.Attribute)and n.attr=='__annotations__'for n in ast.walk(a))
    addition,=[n for n in b.body if isinstance(n,ast.Assign)and any(isinstance(k,ast.Name)and k.id==NEW for k in n.targets)]
    assert ast.unparse(addition.value)==OLD
    b.body.remove(addition)
    sites={id(n)for _,__,v in slots(b)for n in ast.walk(v)}
    changed=[]
    for (fn,k,x),(gn,j,y) in zip(slots(a),slots(b),strict=True):
        assert fn.name==gn.name and k==j
        if not any(isinstance(n,ast.Name)and n.id==NEW for n in ast.walk(y)):continue
        left,right=ast.unparse(x),ast.unparse(y)
        assert left==right.replace(NEW,OLD)
        changed.append((fn.lineno,fn.name,k,left,right))
    hits=[]
    class Restore(ast.NodeTransformer):
        def visit_Name(self,n):
            if n.id==NEW:
                assert isinstance(n.ctx,ast.Load)and id(n)in sites
                hits.append(n.lineno)
                return addition.value
            return n
    assert ast.dump(a)==ast.dump(Restore().visit(b))
    assert len(hits)==sum(v[-1].count(NEW)for v in changed)==40
    return addition.lineno,changed
def objects(code):
    yield code
    for v in code.co_consts:
        if isinstance(v,types.CodeType):yield from objects(v)
def key(v):
    if isinstance(v,types.CodeType):return ('code',v.co_qualname)
    if isinstance(v,tuple):return tuple(map(key,v))
    if isinstance(v,str):return v.replace(NEW,OLD)
    return v
def module_ops(code,skip=0):
    instructions=[n for n in dis.get_instructions(code)if n.opname!='EXTENDED_ARG']
    removed=[(n.opname,n.argval)for n in instructions if skip and n.positions.lineno==skip]
    if skip:
        assert removed==[('LOAD_NAME','list'),('LOAD_NAME','_Record'),('BINARY_SUBSCR',None),('STORE_NAME',NEW)]
    kept=[n for n in instructions if not skip or n.positions.lineno!=skip]
    assert not any(n.opcode in dis.hasjabs or n.opcode in dis.hasjrel for n in kept)
    return [(n.opname,key(n.argval))for n in kept],removed
def compare_code(a,b,line):
    original,_=module_ops(a)
    after,removed=module_ops(b,line)
    assert original==after and a.co_names==tuple(k for k in b.co_names if k!=NEW)
    changed=[]
    digest=hashlib.sha256()
    count=0
    for i,(x,y)in enumerate(zip(objects(a),objects(b),strict=True)):
        assert x.co_qualname==y.co_qualname
        if i:
            for field in ('co_code','co_flags','co_names','co_varnames','co_freevars','co_cellvars',
                 'co_argcount','co_posonlyargcount','co_kwonlyargcount','co_nlocals','co_stacksize','co_exceptiontable'):
                assert getattr(x,field)==getattr(y,field),(x.co_qualname,field)
            digest.update(len(x.co_code).to_bytes(4,'big')+x.co_code)
            count+=1
        u,v=x.co_consts,y.co_consts
        assert key(u)==key(v),x.co_qualname
        if any(not isinstance(c,types.CodeType)and c!=d for c,d in zip(u,v,strict=True)):
            changed.append(x.co_qualname)
    return dict(nonmodule_identical_code=count,nonmodule_code_sha256=digest.hexdigest(),
        normalized_module_ops=len(original),module_inserted=removed,module_raw_bytes=[len(a.co_code),len(b.co_code)],
        changed_annotation_constant_owners=changed)
def imported(code):
    proxy=types.ModuleType('src.agent.proxy_client')
    class LocalClient:
        def __init__(self,**kw):pass
        def post_verbose(self,*a,**kw):raise AssertionError('unexpected client call')
    proxy.ProxyClient=LocalClient
    m=types.ModuleType('trial_agent')
    stubs={'src':types.ModuleType('src'),'src.agent':types.ModuleType('src.agent'),
           'src.agent.proxy_client':proxy,'trial_agent':m}
    with replace_modules.dict(sys.modules,stubs):exec(code,vars(m))
    return m
def hints(before,after,changed):
    p,q=vars(before),vars(after)
    assert p.keys()<=q.keys()and q.keys()-p.keys()=={NEW}
    assert before.__all__==after.__all__==['agent_main']
    assert after._RR==list[before._Record]and typing.get_origin(after._RR)is list
    assert typing.get_args(after._RR)==(after._Record,)
    f,g=before.agent_main,after.agent_main
    assert inspect.signature(f)==inspect.signature(g)and f.__annotations__==g.__annotations__
    assert typing.get_type_hints(f)==typing.get_type_hints(g)
    def declaration():pass
    # Decorators may replace callables, and one affected signature is nested.
    # Resolve each source annotation as a deferred annotation in its own module.
    def resolve(text,scope):
        declaration.__annotations__={'return':text}
        return typing.get_type_hints(declaration,globalns=scope,localns=scope,include_extras=True)['return']
    checked=[]
    for line,fn,field,old,new in changed:
        x=resolve(old,p)
        y=resolve(new,q)
        assert repr(x)==repr(y)and x==resolve(new,dict(p,_RR=after._RR))
        checked.append([line,fn,field,old,new,repr(x)])
    def visible(m):
        funcs=[]
        for name,value in vars(m).items():
            if inspect.isfunction(value)and value.__module__==m.__name__:funcs.append((name,value))
            if inspect.isclass(value)and value.__module__==m.__name__:
                for attr,v in vars(value).items():
                    if isinstance(v,(classmethod,staticmethod)):v=v.__func__
                    if isinstance(v,property):v=v.fget
                    if inspect.isfunction(v):funcs.append((name+'.'+attr,v))
        return {k:v for k,v in funcs if NEW in str(v.__annotations__)or OLD in str(v.__annotations__)}
    orig,alt=visible(before),visible(after)
    assert orig.keys()==alt.keys()
    for name,obj in orig.items():
        assert repr(typing.get_type_hints(obj))==repr(typing.get_type_hints(alt[name])),name
    return dict(exported=before.__all__,signature=str(inspect.signature(f)),module_names_added=[NEW],
         declaration_slots=len(checked),declarations=len({r[0]for r in checked}),
         runtime_callables_checked=sorted(orig),resolved_slots=checked)
def assess(s):
    t=patch(s)
    assert t.count(LINE)==1 and t.replace(LINE,'').replace(NEW,OLD).encode()==s.encode()
    line,changed=structure(s,t)
    a,b=(compile(v,'trial_agent.py','exec',dont_inherit=True,optimize=0)for v in (s,t))
    comparison=compare_code(a,b,line)
    interface=hints(imported(a),imported(b),changed)
    size=len(t.encode())
    assert len(s.encode())-size==382 and size<900000
    return dict(original=sha(s.encode()),compacted=sha(t.encode()),bytes_before=len(s.encode()),
         bytes_after=size,remaining=899999-size,source_rollback=True,expanded_ast_identical=True,
         changed_sites=40,code=comparison,interface=interface)
def main():
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.implementation.name=='cpython'and sys.version_info[:3]==(3,12,15)
    check=sys.argv[1]=='--archive'
    q=J if check else Path(sys.argv[1])
    q.mkdir(exist_ok=True,parents=True)
    src=Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v88.py'
    s=src.read_text()
    assert sha(src.read_bytes())==SOURCE and sha(s.encode())==SOURCE
    t=Path(sys.argv[3]).read_text()if len(sys.argv)>3 else runpy.run_path(str(F/'analysis/v89-plan/trials-Codex.py'))['build']('three89')
    assert sha(t.encode())==COMBINED
    result={}
    for name,source in (('v88',s),('three89',t)):
        r=result[name]=assess(source)
        print(name,r['bytes_after'],r['compacted'],r['code']['nonmodule_identical_code'],r['interface']['declaration_slots'],flush=True)
    f=q/'record-list-Codex.json'
    if check:assert json.loads(f.read_bytes())==json.loads(json.dumps(result))
    else:f.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main()
