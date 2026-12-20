"""Paired replay of the exact 55 historical panels. Store every result."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial45 import *
import panels44 as suite

def evaluate(k):
    return json.loads(json.dumps(suite.panel(k)))

def run(a,directory):
    suite.init(trial(a),directory)
    want=suite.expected()
    out={}
    assert len(want)==55
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(evaluate,k):k for k in sorted(want,key=lambda k:-(want[k]['records'] if k.startswith('basket/') else len(want[k])))}
        for f in as_completed(jobs):
            k=jobs[f]
            r=f.result()
            print(a,k,len(r),'same' if r==want[k] else 'changed',flush=True)
            out[k]=r
    write('other-'+a+'.json.xz',out)

if __name__=="__main__":run(sys.argv[2],Path(sys.argv[1]))
