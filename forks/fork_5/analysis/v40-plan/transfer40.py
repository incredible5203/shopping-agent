"""Replay selected changes against the exact v39 release panels, regenerating every answer."""
from pathlib import Path
import sys,itertools
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
import exercise39 as release
def one(job):
    arm,k=job
    with patch.object(store,'trial',lambda a:trial(arm) if a=='K' else rel.planning().trial(a)):
        rows=scope.group('K') if k=='scope' else transfer.replay(k)
    output=[{k:str(v) for k,v in x.items()} for x in rows]
    print(arm,k,len(output),flush=True)
    return output
if __name__=='__main__':
    assert __debug__
    transfer,scope,store=setup(Path(sys.argv[1]))
    want=release.panel_expected()
    arms=sys.argv[2:] or ['B','R']
    assert len(set(arms))==len(arms)
    jobs=list(itertools.product(arms,want))
    with ProcessPoolExecutor(4) as pool:
        out={a+'/'+k:v for (a,k),v in zip(jobs,pool.map(one,jobs))}
    for k in want:assert want[k]==out['B/'+k],k
    (HERE/'panels.json.xz').write_bytes(lzma.compress(json.dumps(out,sort_keys=True).encode()))
