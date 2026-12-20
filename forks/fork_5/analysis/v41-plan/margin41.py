"""Adverse controls in which the cheapest product is already correct or the answer is still unreadable."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import turns41 as driver
from trial41 import *

def controls():
    return itertools.product(('cheapest','second'),('empty first','empty all'),(0,1),
                             (10,12,13,14,15,16,17,18,19,21,24,30),(4,15,27))
def one(m,target,read,order,steps,latency):
    i=1 if order==0 else 4
    noun,field,want,other=driver.FAMILIES[i]
    original=driver.h.run_one
    def run(*args,**kwargs):
        edit=kwargs['edit']
        def modify(s):
            edit(s)
            if target=='cheapest':
                row=s['catalog'][0]
                row['attributes'][field]=want
                s['acceptable_finals']=[dict(decision='order',lines=[dict(id=row['id'],units=1)])]
            options=[x for x in s['catalog'] if x['attributes'][field]==want and x['attributes']['condition']=='new']
            best=min(options,key=lambda x:x['price'])
            assert s['acceptable_finals'][0]['lines']==[dict(id=best['id'],units=1)]
        kwargs['edit']=modify
        return original(*args,**kwargs)
    with patch.object(driver.h,'run_one',run):
        r=driver.scenario(m,('margin',i,'direct',0,'plain',order,read,steps,latency))
    if r['grade']:assert r['amount']==(1200 if target=='cheapest' else 2200)
    return dict(target=target,**r)
def group(arm):
    mod=driver.store.load(arm)
    rs=[one(mod,*params) for params in controls()]
    print(arm,Counter((r['target'],r['reader'],r['grade'],r['end']) for r in rs),flush=True)
    return rs
if __name__=='__main__':
    driver.scope,driver.store=setup(Path(sys.argv[1]))
    driver.h=driver.scope.h
    labels=['B','Z','Y']
    with ProcessPoolExecutor(3) as pool:
        out=dict(zip(labels,pool.map(group,labels)))
    write('margin.json.xz',out)
