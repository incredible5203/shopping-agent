"""Paired decisions, including ungraded changes. Each family runs in a new interpreter."""
from pathlib import Path
import json,sys
from collections import Counter
from hashlib import sha256
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate28 as v
sys.path.insert(0,str(v.HERE.parent/'v27-build'))
import independent27 as previous
if len(sys.argv)>1 and sys.argv[1]=='groups':
    sys.modules.pop('build',None)
    sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
    import dispatch27 as store
import probe27 as lab
sys.path[:0]=[str(v.HERE),str(v.HERE.parent/'v27-plan')]
import fresh27
t=lab.t
x=lab.i.p.x
api=t.api

def read(name,arm):
    path=v.write(arm)
    if name=='groups':
        import dispatch27 as store
        with patch.object(previous,'store',store,create=True):
            return previous.groups(store.h.load(path))
    if name in ('orders','fibers'):return getattr(previous,name)(api['load'](path))
    if name in ('context','approvals','events','fabrics'):return getattr(fresh27,name)(api['load'](path))
    if name in ('new-end','new-authority','new-settle','new-fabric'):
        sys.modules["study28"]=sys.modules[__name__]
        import cases28
        return cases28.measure(name[4:],path)
    return lab.observe(name,path)

def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

def compare(rows,base):
    assert rows.keys()==base.keys()
    count=Counter(n=len(rows))
    changes={}
    for k,r in rows.items():
        b=base[k]
        if b!=r:changes[k]=r
        for key in ('valid','wrong','bought','repeat','done','complete','calls','messages','notified','held','allowed','graded','misleading'):
            if type(r.get(key)) in (int,bool):count[key]+=int(r[key])
        for key,good in [('valid',True),('wrong',False),('done',True),('complete',True)]:
            if key in b and key in r and bool(b[key])!=bool(r[key]):
                count[('gain_' if bool(r[key])==good else 'loss_')+key]+=1
        if b.get('wire')!=r.get('wire'):count['wire_changes']+=1
        if r.get('calls',0)>b.get('calls',0):count['extra_calls']+=r['calls']-b['calls']
    return dict(totals=count,digest=digest(rows),changes=changes)

def run(name,arms):
    result={}
    for arm in ('base',*arms):
        rows=json.loads(json.dumps(read(name,arm),default=sorted))
        if arm=='base':
            base=rows
            if name in ('groups','orders','fibers'):
                assert rows==v.c.read(v.HERE.parent/'v27-build/out'/('new-'+name+'.json'))['source']['rows']
        result[arm]=dict(**v.c.info(v.variant(arm)),**compare(rows,base))
        if arm=='base':result[arm]['rows']=rows
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
