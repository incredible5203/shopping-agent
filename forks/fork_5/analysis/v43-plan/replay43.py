"""Paired historical behavior and exact actions for all outstanding disclosed needs."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial43 import *
import panels42 as suite

def evaluate(k):return json.loads(json.dumps(suite.panel(k)))
def inherited(a,directory):
    suite.init(trial(a),directory)
    want=suite.expected()
    out={}
    keys=[k for k in want if k not in ('parsed','turns')]
    assert len(keys)==39
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(evaluate,k):k for k in sorted(keys,key=lambda k:-(want[k]['records'] if k.startswith('basket/') else len(want[k])))}
        for f in as_completed(jobs):
            k=jobs[f]
            r=f.result()
            print(a,k,len(r),'same' if r==want[k] else 'changed',flush=True)
            out[k]=r
    write('other-'+a+'.json.xz',out)

def trace(a):
    keys=[int(x['id']) for x in rows(E/'decisions.csv') if x['arm']=='G' and x['group'].startswith('disclosed /')]
    assert len(set(keys))==len(keys)==18
    cases=list(t.designs())
    fn=t.h.run_one
    out={}
    m=store.load(a)
    for i in keys:
        actions=[]
        def record(*args,**kw):
            z=fn(*args,**kw)
            actions.extend([e['tool'],e['args']] for e in z['log'])
            return z
        with patch.object(t.h,'run_one',record):r=reader.run(m,cases[i])
        assert r['actions']==sha(json.dumps(actions,sort_keys=True).encode())[:20]
        out[str(i)]=actions
    return out
def run(job):
    a,k=job
    return t.group(a) if k=='turns' else trace(a) if k=='trace' else reader.group(a)

if __name__=='__main__':
    directory=Path(sys.argv[1])
    if len(sys.argv)>2:
        inherited(sys.argv[2],directory)
    else:
        t,reader,store=setup(directory)
        jobs=list(itertools.product(('B','TRVJ','TRV'),('turns','parsed','trace')))+[(a,'parsed') for a in ('X','A','D','K','P','Q','T','R','V','J','RVJ','N')]
        with ProcessPoolExecutor(5) as pool:
            data={a+'/'+k:r for (a,k),r in zip(jobs,pool.map(run,jobs))}
        data=json.loads(json.dumps(data))
        assert data['B/turns']==suite.expected()['turns'] and data['B/parsed']==suite.expected()['parsed']
        write('reading.json.xz',data)
