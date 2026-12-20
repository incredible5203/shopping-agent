"""Replay old baskets with v47 controls. Keep every changed candidate trajectory."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial48 import *
from market47 import driver,st,cross,risks,verify,digest,pair,GROUPS,original
import fresh47 as fresh
ALL=(*GROUPS,'fresh')
@lru_cache(None)
def controls():
    edits=old.packed('edits.json.xz')
    d={g:{k:edits.get(g+'/'+k,x) for k,x in original(g).items()} for g in GROUPS}
    d['fresh']={k:r['NGJ'] for k,r in old.packed('fresh.json.xz').items()}
    b=old.packed('bounded.json.xz')
    assert b['source']==rel.SHA
    for g,r in d.items():
        exp={k:v for t,values in b['groups'].items() if t.startswith('fresh') and g=='fresh' or g==t for k,v in values.items()}
        assert {k:digest(x) for k,x in r.items()}==exp
    return d

def worker(job):
    a,g,screen=job
    mod=driver.fresh(trial(a))
    cases={fresh.case(c):c for c in fresh.designs()}
    data={}
    for k,x in controls()[g].items():
        if screen and (k.split('/')[2]!='0' or k.split('/')[1] not in ('yes','open')):continue
        y=fresh.play(mod,cases[k]) if g=='fresh' else driver.normalize((driver.one if g in driver.PANELS else cross.one)(mod,g,k))
        if a=='B':assert x==y
        r=pair(g,k,x,y)
        if x!=y:data[k]=dict(row=r,record=y)
    print(a,g,len(data),Counter((v['row']['before'],v['row']['after']) for v in data.values()),Counter(f for v in data.values() for f in v['row']['flags']),flush=True)
    return data

if __name__=='__main__':
    screen='--screen' in sys.argv
    arms=[x for x in sys.argv[2:] if not x.startswith('--')] or ARMS
    d={a:{} for a in arms}
    controls()
    with ProcessPoolExecutor(4) as pool:
        jobs={pool.submit(worker,(a,g,screen)):(a,g) for a in arms for g in (('limits38','names38','fresh') if screen else ALL)}
        for f in as_completed(jobs):
            a,g=jobs[f]
            d[a][g]=f.result()
    write(sys.argv[1]+'.json.xz',d)
