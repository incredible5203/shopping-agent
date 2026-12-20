"""Paired replay of the exact 65 non-basket panels. Store every result."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial49 import *
import panels46 as suite

def evaluate(k):
    return json.loads(json.dumps(suite.panel(k)))

def run(a,directory):
    suite.init(trial(a),directory)
    want=suite.expected()
    out={}
    assert len(want)==73
    want={k:v for k,v in want.items() if not k.startswith("basket/")}
    assert len(want)==65
    cache=Path(sys.argv[3])/sha(trial(a).encode()) if len(sys.argv)>3 else None
    if cache:
        cache.mkdir(exist_ok=True,parents=True)
        for k in want:
            p=cache/(k.replace('/','_')+'.json')
            if p.exists():
                out[k]=json.loads(p.read_bytes())
                assert len(out[k])==len(want[k])
    with ProcessPoolExecutor(4) as pool:
        jobs={pool.submit(evaluate,k):k for k in sorted(want,key=lambda k:-(want[k]['records'] if k.startswith('basket/') else len(want[k]))) if k not in out}
        for f in as_completed(jobs):
            k=jobs[f]
            r=f.result()
            print(a,k,len(r),'same' if r==want[k] else 'changed',flush=True)
            out[k]=r
            if cache:
                p=cache/(k.replace('/','_')+'.json')
                p.with_suffix('.tmp').write_text(json.dumps(r))
                p.with_suffix('.tmp').replace(p)
    assert set(want)==set(out)
    write('other-'+a+'.json.xz',out)

if __name__=="__main__":run(sys.argv[2],Path(sys.argv[1]))
