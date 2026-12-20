"""Replay all 19 v48 groups added to the earlier 65. Compare raw rows before hashing."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial49 import *
import panels48 as suite
def run(a,directory):
    raw=trial(a)
    suite.init(raw,directory)
    want={k:v for k,v in suite.expected().items() if k.startswith('basket/')}
    assert len(want)==19
    out={}
    for part in (False,True):
      with ProcessPoolExecutor(3) as pool:
        jobs={pool.submit(suite.panel,k):k for k in sorted(want,key=lambda k:-len(want[k])) if (k=='basket/dispatch')==part}
        for f in as_completed(jobs):
            k=jobs[f]
            r=json.loads(json.dumps(f.result()))
            print(a,k,len(r),'same' if r==want[k] else 'changed',flush=True)
            out[k]=r
    assert out==want
    write('basket-'+a+'.json',dict(sha256=sha(raw.encode()),groups=suite.digests(out)))
if __name__=='__main__':run(sys.argv[2],Path(sys.argv[1]))
