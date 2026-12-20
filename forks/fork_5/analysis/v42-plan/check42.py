"""Replay v41 task controls. The outer key fixes the program, inner labels retain driver conventions."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
import panels41 as prior

def evaluate(k):
    r=json.loads(json.dumps(prior.panel(k)))
    if k.startswith('basket/'):return r
    return r
def inherited(a,directory):
    prior.init(trial(a),directory)
    want=prior.expected()
    out={}
    keys=[k for k in want if k not in ('parsed','turns')]
    assert len(keys)==30
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(evaluate,k):k for k in sorted(keys,key=lambda k:-(want[k]['records'] if k.startswith('basket/') else len(want[k])))}
        for f in as_completed(jobs):
            k=jobs[f]
            r=f.result()
            print(a,k,len(r),'same' if r==want[k] else 'changed',flush=True)
            out[k]=r
    write('other-'+a+'.json.xz',out)

def run(job):
    a,k=job
    r=t.group(a) if k=='turns' else reader.group(a)
    return r

if __name__=='__main__':
    directory=Path(sys.argv[1])
    if len(sys.argv)>2:
        inherited(sys.argv[2],directory)
    else:
        t,reader,store=setup(directory)
        jobs=list(itertools.product(('B','W','G','GW'),('turns','parsed')))+[(a,'parsed') for a in ('H','X','E','N','C')]
        with ProcessPoolExecutor(5) as pool:
            data={a+'/'+k:r for (a,k),r in zip(jobs,pool.map(run,jobs))}
        data=json.loads(json.dumps(data))
        assert data['B/turns']==prior.expected()['turns'] and data['B/parsed']==prior.expected()['parsed']
        write('reading.json.xz',data)
