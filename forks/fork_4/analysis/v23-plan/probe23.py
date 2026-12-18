"""Replay physical v22 development panels and compare every wire against the pin."""
from collections import Counter
import json,inspect,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate23 as v
sys.path.insert(0,str(v.HERE.parent/'v22-build'))
import fresh22 as fresh
import boundaries22 as limits
import opening22 as goods
import panels22 as older
x=older.x
PLAN='OTPRADLHVY'

def original(name):
    if name.startswith('new-'):
        return v.c.read(v.HERE.parent/'v22-build/out'/(name+'.json'))['source']['rows']
    d=v.c.read(v.HERE.parent/'v22-plan/out'/(name+'.json'))
    return d['base']['rows']|d[PLAN]['rows']


def driver(func,old,new):
    env=vars(sys.modules[func.__module__]).copy()
    exec(compile(v.swap(inspect.getsource(func),old,new),'diagnosis.py','exec'),env)
    return env[func.__name__]


def observe(name,code,path):
    if name=='new-permission':
        fn=driver(fresh.permission,"if kind in ('dual','quote','phase','substitute'):","if kind in ('quote','phase','substitute'):")
        return fn(fresh.api['load'](path))
    if name.startswith('new-'):
        tag=name[4:]
        if tag in ('currency','lifecycle'):
            import boundary22
            return getattr(boundary22,tag)((x.d.f.load if tag=='currency' else fresh.api['load'])(path))
        return getattr(fresh,tag)((x.d.f.load if tag=='payments' else fresh.api['load'])(path))
    if name=='opening22':
        fn=driver(goods.run,"('base','O','OM','I','IM','OT','OMT','OK','K',ARM)","('base',)")
        with patch.object(goods.v,'write',lambda arm:path):return fn()['base']['rows']
    if name in ('authorization','claims','charge'):
        return getattr(limits,name)((x.d.f.load if name=='charge' else fresh.api['load'])(path))
    if name=='payment':
        rows=older.new.payments(path)
    elif name=='checkout':
        a=x.d.f.load(path)
        # Keep natural non-completions observable in deliberately adverse arms.
        episode=driver(x.episode,"assert bool(edit)!=r['finished'] and seen[0]","assert seen[0]")
        rows={}
        for k in original(name):
            shape,tag,n,edit=k.split('/')
            rows[k]=episode(a,(tag,shape,int(n),'' if edit=='direct' else edit))
    else:raise ValueError(name)
    for r in rows.values():
        r['wrong']=r['grade']=='block' and r['repeat']
        r['valid']=r['grade']=='retry' and r['repeat']
    return rows


def compare(rows,base):
    changes={}
    counts=Counter()
    for k,r in rows.items():
        b=base[k]
        def bad(r):return r.get('adverse',r.get('wrong',r.get('unsafe',False)))
        def done(r):return r.get('done',r.get('complete',r.get('finished',False)))
        def calls(r):return r.get('calls',r.get('requests',0))
        changed=r['wire']!=b['wire']
        counts.update(n=1,valid=r['valid'],wrong=bad(r),done=done(r),new_open=done(b) and not done(r),
            added=bad(r) and not bad(b),lost=b['valid'] and not r['valid'],gained=not b['valid'] and r['valid'],
            blocked=bad(b) and not bad(r),changed=changed,extra=max(0,calls(r)-calls(b)),calls=calls(r),
            ungraded=changed and (r.get('grade')=='preserve' or not r.get('graded',True)),
            bad_rewrite=r.get('bad_rewrite',False),false_message=r.get('false_message',r.get('bad_claim',False)))
        if b!=r:changes[k]=r
    return dict(totals=counts,changes=changes)


def run(name,arms):
    base=original(name)
    report={}
    for code in ('base',*arms):
        path=v.write(code)
        rows=json.loads(json.dumps(observe(name,code,path)))
        assert rows.keys()==base.keys()
        if code=='base':
            assert rows==base,[(k,set(f for f in r if r[f]!=base[k].get(f))) for k,r in rows.items() if r!=base[k]][:3]
        report[code]=dict(**v.c.info(path.read_text()),**compare(rows,base))
    return report


if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
