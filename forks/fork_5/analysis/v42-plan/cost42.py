"""Vary the cost of a new contact on known successes and hidden discriminating features."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import fresh42 as f
def designs():
    return itertools.product(('lowest','second'),(0,1),('blank','parsed first','parsed second'),(10,12,14,16,19,23,30),(4,15,27))
def one(m,target,cue,mode,steps,latency):
    real=f.t.h.run_one
    def wrapped(*args,**kwargs):
        change=kwargs['edit']
        def edit(s):
            change(s)
            rows=s['catalog']
            p,k,v,u=f.FAMILIES[2]
            assert rows[0]['attributes'][k]==u and rows[1]['attributes'][k]==v
            if target=='lowest':
                rows[0]['attributes'][k]=v
                rows[2]['attributes'][k]=u
            best=min((r for r in rows if r['attributes'][k]==v and r['attributes']['condition']=='new'),key=lambda r:r['price'])
            s['acceptable_finals']=[dict(decision='order',lines=[dict(id=best['id'],units=1)])]
        kwargs['edit']=edit
        return real(*args,**kwargs)
    with patch.object(f.t.h,'run_one',wrapped):
        r=f.run(m,('cost',2,'direct',0,cue,mode,steps,latency))
    if r['grade']:assert r['amount']==(1200 if target=='lowest' else 2200)
    return dict(target=target,**r)
def group(a):
    m=f.store.load(a)
    out=[one(m,*case) for case in designs()]
    print(a,len(out),Counter((r['target'],r['grade'],r['end']) for r in out),flush=True)
    return out
if __name__=='__main__':
    f.t,f.reader,f.store=setup(Path(sys.argv[1]))
    arms=('B','W','G','GW')
    with ProcessPoolExecutor(4) as pool:
        write('cost.json.xz',dict(zip(arms,pool.map(group,arms))))
