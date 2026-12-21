"""Reverse every private alias, check its binding sites and compare executed code bodies."""
from pathlib import Path
import ast,sys,runpy,typing,inspect,json,hashlib
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J.parent/'v90-plan/change-alias-Codex.py'))
R=A['R']
names={k:count for old,k,count in T['table']}
expanded={k:ast.unparse(ast.parse(old,mode='eval').body)for old,k,count in T['table']}
A['structure'].__globals__.update(EXPECTED=names,RETURN=expanded)
def check(arm):
    s=T['build'](arm)
    t=T['D']['restore'](s,T['table'])
    anchor='        eta_reply='+T['arrival']+'\n'
    assert t.count(anchor)==1 and t.count('eta_reply')==4
    raw=t.replace(anchor,'').replace('eta_reply',T['arrival'])
    assert T['slim'](raw)==s
    if arm=='slim':assert raw==T['base']
    fields,skip=A['structure'](t,s)
    a,b=[compile(z,'trial','exec',dont_inherit=True)for z in (t,s)]
    left,_=A['operations'](a)
    right,added=A['operations'](b,skip)
    assert left==right
    assert [v for k,v in added if k=='STORE_NAME']==list(names)
    digest=hashlib.sha256()
    for i,(before,after)in enumerate(zip(R['objects'](a),R['objects'](b),strict=True)):
        if not i:continue
        for f in ('co_qualname','co_code','co_flags','co_names','co_varnames','co_freevars','co_cellvars',
                 'co_argcount','co_posonlyargcount','co_kwonlyargcount','co_nlocals','co_stacksize','co_exceptiontable'):
            assert getattr(before,f)==getattr(after,f),before.co_qualname
        assert A['canonical'](before.co_consts)==A['canonical'](after.co_consts)
        digest.update(before.co_code)
    u,v=map(R['imported'],(t,s))
    assert vars(v).keys()-vars(u).keys()==names.keys()and vars(u).keys()<=vars(v).keys()
    assert inspect.signature(u.agent_main)==inspect.signature(v.agent_main)
    assert typing.get_type_hints(u.agent_main)==typing.get_type_hints(v.agent_main)
    assert u.__all__==v.__all__==['agent_main']
    def resolve(scope,expression):
        def probe():pass
        probe.__annotations__={'return':expression}
        return typing.get_type_hints(probe,globalns=scope,localns=scope,include_extras=True)['return']
    for pos,name,slot,old,new in fields:
        assert A['canonical'](new)==old
        assert repr(resolve(vars(u),old))==repr(resolve(vars(v),new))
        assert resolve(vars(v),old)==resolve(vars(v),new)
    return dict(raw=T['meta'](raw),shared_expression=T['meta'](t),final=T['meta'](s),
        fields=len(fields),uses=names,functions=len(set(v[0]for v in fields)),unchanged_bodies=i,
        digest=digest.hexdigest(),module_additions=[(op,repr(value))for op,value in added])
if __name__=='__main__':
    assert sys.version_info[:3]==(3,12,15)and sys.flags.isolated and sys.flags.dont_write_bytecode
    result=json.dumps({n:check(n)for n in ('slim','terms92')},sort_keys=True,indent=1)+'\n'
    q=Path(sys.argv[1]).resolve()
    f=q/'types-Codex.json'
    if q==J:assert f.read_text()==result
    else:f.write_text(result)
