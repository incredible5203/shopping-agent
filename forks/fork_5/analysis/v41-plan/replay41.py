"""Use the v40 release drivers intact and compare to their frozen records."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
import panels40 as old

def one(job):
    arm,k=job
    code=trial(arm)
    original=old.store.trial
    def select(a):return code if a==old.FINAL else original(a)
    with patch.object(old.trials,'trial',select),patch.object(old.store,'trial',select):
        return old.panel(k)

if __name__=='__main__':
    assert __debug__
    labels=sys.argv[2:] or ['B','Y']
    old.init(BASE,Path(sys.argv[1]))
    expected=old.expected()
    jobs=list(itertools.product(labels,sorted(expected,key=lambda k:-len(expected[k]))))
    records={}
    with ProcessPoolExecutor(4) as pool:
        futures={pool.submit(one,job):job for job in jobs}
        for fut in as_completed(futures):
            a,k=futures[fut]
            rows=fut.result()
            assert len(rows)==len(expected[k])
            print(a,k,len(rows),'diff',sum(x!=y for x,y in zip(rows,expected[k])),flush=True)
            if a=='B':assert rows==expected[k],k
            records[a+'/'+k]=rows
    write('replay.json.xz',records)
