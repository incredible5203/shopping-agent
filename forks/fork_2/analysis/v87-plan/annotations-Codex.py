"""Independently compare type values, executable functions and public entry arguments."""
from pathlib import Path
import ast,runpy,inspect,typing,json,sys
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
load=runpy.run_path(str(J.parent/'v21-instruments/fixture_store.py'))['load']
def funcs(mod):
    for k,obj in vars(mod).items():
        if getattr(obj,'__module__',None)!=mod.__name__:continue
        if inspect.isfunction(obj):yield k,obj
        elif inspect.isclass(obj):
            for m,f in vars(obj).items():
                if isinstance(f,(staticmethod,classmethod)):f=f.__func__
                if inspect.isfunction(f):yield k+'.'+m,f
def annotations(s,mod):
    forms=[]
    for f in ast.walk(ast.parse(s)):
        if not isinstance(f,ast.FunctionDef):continue
        for n in [f.returns]+[a.annotation for a in f.args.args+f.args.posonlyargs+f.args.kwonlyargs]:
            if n is not None:
                t=ast.unparse(n)
                if '_Record'in t or 'dict[str, Any]'in t:forms.append((f.name,repr(eval(t,vars(mod)))))
    return sorted(forms)
def check(q,arms=('slim','pay','edit','together','confirmed','verified')):
    result={}
    for arm in arms:
        original=T['base']
        if arm in ('pay','together','verified'):original=T['A']['patch'](original)
        if arm in ('edit','together'):original=T['R']['patch'](original)
        if arm in ('confirmed','verified'):original=T['R']['confirmed'](original)
        proof=T['proof'](original)
        reduced=T['build'](arm)
        assert T['share'](original)==reduced
        a,b=q/'unshared.py',q/'reduced.py'
        a.write_text(original)
        b.write_text(reduced)
        left,right=[load(str(path))[0]for path in (a,b)]
        assert str(inspect.signature(left.agent_main))==str(inspect.signature(right.agent_main))
        x,y=map(lambda m:dict(funcs(m)),(left,right))
        assert x.keys()==y.keys()and 'agent_main'in x
        changed=occurrences=0
        for name,f in x.items():
            g=y[name]
            assert f.__code__.co_code==g.__code__.co_code and f.__code__.co_names==g.__code__.co_names,name
            if f.__annotations__==g.__annotations__:continue
            changed+=1
            occurrences+=sum(t.count('_Record')for t in g.__annotations__.values())
            u=typing.get_type_hints(f,vars(left))
            v=typing.get_type_hints(g,vars(right))
            assert u.keys()==v.keys() and all(repr(u[t])==repr(v[t])for t in u),name
        assert 0<occurrences<=proof['annotations']==184 and proof['bytes_saved']==1082
        before=annotations(original,left)
        assert before==annotations(reduced,right)

        result[arm]=dict(proof,functions=len(x),changed=changed,exposed_uses=occurrences,expressions=len(before),signature=str(inspect.signature(right.agent_main)))
    return result
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
