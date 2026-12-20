"""Run physical working and distribution files through the pinned proposal."""
from pathlib import Path
import sys,csv,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build46 import *

def expected():return read('../v46-plan/inherited-CREDPJHAVQ.json')

def run(name,keys=None):
    raw=source(name)
    assert raw==approved()
    original=planning()
    with patch.object(sys,'argv',['legacy',FINAL]),patch.object(original,'trial',lambda a:raw):
        import legacy46 as driver
    assert driver.src==raw==driver.live.src
    order=keys or driver.live.rel.order()+list(driver.live.rel.EXTRA)
    if not keys:
        order.insert(2,order.pop(order.index('review38')))
        order.insert(3,order.pop(order.index('judgment37')))
    wanted=expected()
    assert len(wanted)==243 and set(order)<=wanted.keys()
    result={}
    with ProcessPoolExecutor(6) as pool:
        jobs={pool.submit(driver.test,k):k for k in order}
        for f in as_completed(jobs):
            k=jobs[f]
            actual=json.loads(json.dumps(f.result()))
            assert actual==wanted[k],(k,actual,wanted[k])
            result[k]=actual
            print(name,k,'ok',flush=True)
    assert source(name)==raw
    return result

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    assert name in SOURCES[:2]
    suffix='agent' if name=='agent.py' else 'dist'
    data=run(name,sys.argv[2:])
    if not sys.argv[2:]:
        assert data==expected()
        write(suffix+'-tests.json',dict(sha256=SHA,source=name,groups=data))
