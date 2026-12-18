"""Paired, row-level comparisons on unchanged test inputs. One family per process."""
from pathlib import Path
from collections import Counter
import json,sys
from hashlib import sha256
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate29 as v
sys.path[:0]=[str(v.HERE.parent/where) for where in ('v28-build','v28-plan','v27-plan')]
def read(name,arm):
    path=v.write(arm)
    if name in ('joint','approval','payment','fabric'):
        global b
        if 'b' not in globals():
            import importlib.util
            spec=importlib.util.spec_from_file_location('physical28',v.HERE.parent/'v28-build/independent.py')
            b=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(b)
        if name=='joint':
            sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
            import dispatch27 as d
            b.d=d
            return b.joint(d.h.load(path))
        import study28 as s
        b.s=s
        return getattr(b,name)((s.x.d.f.load if name=='payment' else s.api['load'])(path))
    if name=='checkout':
        import checkout as x
        return x.observe(x.d.f.load(path))
    if name=='cross':
        import cross28 as x
        a=x.d.h.load(path)
        keys=v.c.read(x.v.HERE/'out/final-cross.json')['base']['rows']
        prompts=dict(ready='Your cart is ready. Do you approve buying it?',generic='Do you approve this cart?',direct='May I place this order?')
        return {key:x.trip(a,need,facts,mode,prompts[q]) for key in keys
                 for need,facts,mode,q in [key.split('/')]}
    if name in ('fresh-confirmation','fresh-ending','fresh-settlement','fresh-fibers','fresh-statements'):
        import stores29 as t
        return t.run(name[6:],path)
    import study28 as s
    with patch.object(s,'v',v):return s.read(name,arm)

def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True,default=sorted).encode()).hexdigest()

def compare(base,rows):
    assert base.keys()==rows.keys()
    counts=Counter(n=len(rows))
    changes={}
    for k,r in rows.items():
        b=base[k]
        if b!=r:changes[k]=r
        for field in ('wrong','valid','graded','done','complete','bought','calls','messages','order','unknown_order',
                      'unauthorized','repeat_after_exit','supported_retry','finished','paid','notified','invalid_notice',
                      'rejected_order','new_exit','delivered','proof','pending','intact','unsupported','recovered','open'):
            if type(r.get(field)) in (bool,int):counts[field]+=int(r[field])
        for field,good in (('valid',True),('wrong',False),('done',True),('complete',True),('finished',True),
                           ('supported_retry',True),('unknown_order',False),('invalid_notice',False)):
            if field in r and bool(r[field])!=bool(b[field]):counts[('gain_' if bool(r[field])==good else 'loss_')+field]+=1
        if r.get('wire')!=b.get('wire'):
            counts['wire_changes']+=1
            if r.get('graded') is False:counts['ungraded_changes']+=1
        for f in ('calls','messages'):
            if r.get(f,0)>b.get(f,0):counts['extra_'+f]+=r[f]-b[f]
    return dict(digest=digest(rows),totals=counts,changes=changes)

def run(name,arms):
    report={}
    for arm in ['base',*arms]:
        rows=json.loads(json.dumps(read(name,arm),default=sorted))
        if arm=='base':
            base=rows
            if name in ('approval','payment','joint','fabric','checkout'):
                tag='new-'+name if name!='checkout' else name
                assert base==v.c.read(v.HERE.parent/'v28-build/out'/(tag+'.json'))['source']['rows']
            elif name=='cross' or (v.HERE.parent/'v28-plan/out'/('final-'+name+'.json')).exists() and not name.startswith('fresh-'):
                ref=v.c.read(v.HERE.parent/'v28-plan/out'/('final-'+name+'.json'))
                if 'VXFR' in ref and 'rows' in ref['base']:
                    assert base==(ref['base']['rows']|ref['VXFR']['changes']),name
        report[arm]=dict(**v.c.info(v.variant(arm)),**compare(base,rows))
        if arm=='base':report[arm]['rows']=base
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True,default=sorted))
