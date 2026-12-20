"""Resolve action digests into the actual ordered calls, including any extra store reads."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import margin41 as margin, cost42 as c,conflict42
def one(job):
    a,panel=job
    mod=store.load(a)
    results={}
    keys={'parsed':[301,304,313,337,340,349,335,371],'conflict':[12,14,16],
          'margin':list(range(288))}[panel]
    cases=list(t.designs() if panel=='parsed' else margin.controls() if panel=='margin' else conflict42.designs())
    fn=t.h.run_one
    for i in keys:
        actions=[]
        def record(*args,**kw):
            z=fn(*args,**kw)
            actions.extend([e['tool'],e['args']] for e in z['log'])
            return z
        with patch.object(t.h,'run_one',record):
            if panel=='parsed':r=reader.run(mod,cases[i])
            elif panel=='conflict':r=c.one(mod,*cases[i])
            else:r=margin.one(mod,*cases[i])
        assert r['actions']==sha(json.dumps(actions,sort_keys=True).encode())[:20]
        results[str(i)]=actions
    print(a,panel,len(results),Counter(tool for v in results.values() for tool,args in v),flush=True)
    return results
if __name__=='__main__':
    t,reader,store=setup(Path(sys.argv[1]))
    assert margin.driver is t
    c.f.t,c.f.reader,c.f.store=t,reader,store
    jobs=list(itertools.product(('B','G'),('margin','parsed','conflict')))+[('GW','conflict')]
    with ProcessPoolExecutor(4) as pool:
        write('paths.json.xz',{a+'/'+p:d for (a,p),d in zip(jobs,pool.map(one,jobs))})
