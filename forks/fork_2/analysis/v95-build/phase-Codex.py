"""Repeat all approved physical outcomes on the final source including mixed order and perturbations."""
from pathlib import Path
from multiprocessing import get_context
import runpy,sys,json,lzma,inspect
J=Path(__file__).resolve().parent
P=J.parent/'v95-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(P/'residual-Codex.py'))
D=R['D']
pack,sha,read=D['pack'],D['sha'],I['read']
def pair(root,a):
    assert a in ('base94','bound95')
    p=root/'arms'/('proof95.py'if a=='bound95'else'base94.py')
    assert sha(p.read_bytes())==I['PIN'if a=='bound95'else'BASE']
    return D['K']['N']['H']['FIX']['load'](str(p))
def check(n):
    if n=='order':
        env=dict(D['schedule'].__globals__,pair=pair,original=delta)
        code=inspect.getsource(D['schedule']).replace("sorted(archive[n]['bound95'])","sorted(original[n]['bound95'])")
        assert "sorted(original[n]['bound95'])"in code
        exec(code,env)
        order=env['schedule']((q,'bound95'))
        assert order['rows']==1286 and len(set(order['schedules']))==1
        return n,order
    if n=='probes':
        A=runpy.run_path(str(P/'probes-Codex.py'))
        A['D']['pair']=pair
        rec=read(P/'probes-Codex.json')
        guards=A['guards'](q)
        assert guards['counters']==rec['guards']['counters']
        examples=json.loads(json.dumps(A['trace'](q,'bound95'),default=lambda m:dict(match=m[0])))
        (q/'probe-details.json').write_text(json.dumps(dict(guards=guards,examples=examples),sort_keys=True,indent=1)+'\n')
        return n,dict(guards=guards['counters'],examples=sha(pack(examples)))
    if n=='residual':
        m,cs,b=R['visit'],R['cases'](),D['unpack'](P/'residual-Codex.json.xz')['bound95']
    else:
        m,cs,b=D['reference'](n)
        b=b|delta[n]['bound95']
    mod=pair(q,'bound95')
    assert cs.keys()==b.keys()
    changed={}
    for k,c in cs.items():
        t=D['M']['visit'](m,mod,c)
        if t!=b[k]:changed[k]=t
    (q/(n+'.delta.xz')).write_bytes(lzma.compress(pack(changed),preset=2))
    print(n,len(changed),'differences',flush=True)
    return n,dict(n=len(cs),inputs=sha(pack(cs)),observed=sha(pack(b)),revised=sha(pack(b|changed)),changed=len(changed))
if __name__=='__main__':
    q=Path(sys.argv[1])
    if '--rescore'in sys.argv or '--time'in sys.argv:
        delta=D['unpack'](P/'decision-Codex.json.xz')
        override={n:D['unpack'](q/(n+'.delta.xz'))for n in list(delta)+['residual']}
        def adjusted(p):
            x=D['G']['unpack'](p)
            if p==P/'decision-Codex.json.xz':
                for n in x:x[n]['bound95'].update(override[n])
            return x
        D['schedule'].__globals__['unpack']=adjusted
    if '--time'in sys.argv:
        A=runpy.run_path(str(P/'cost-Codex.py'))
        A['D']['pair']=pair
        env=dict(A)
        env['D']=dict(A['D'],unpack=adjusted)
        exec(inspect.getsource(A['measure']).replace("set(sorted(changed)[::31])","set(sorted(delta[n]['bound95'])[::31])"),dict_env:=dict(env,delta=delta))
        data=dict_env['measure'](q)
        (q/'timing.json.xz').write_bytes(lzma.compress(pack(data),preset=3))
        print(A['stats'](data)['all'])
    elif '--rescore'in sys.argv:
        data=read(q/'panels95.json')
        for n in ('order','probes'):data[n]=check(n)[1]
        (q/'phase.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
        (q/'changes.json.xz').write_bytes(lzma.compress(pack({n:v for n,v in override.items()if v}),preset=3))
    else:
        delta=D['unpack'](P/'decision-Codex.json.xz')
        data={}
        with get_context('fork').Pool(6,maxtasksperchild=4)as pool:
            for n,r in pool.imap_unordered(check,['residual','scheduled']+[n for n in delta if n!='scheduled']):
                print(n,r.get('n'),flush=True)
                data[n]=r
        (q/'panels95.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
