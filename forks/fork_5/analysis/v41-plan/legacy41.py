"""Independent candidate comparison. The historical ledger and checks remain unmodified."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
ARM=sys.argv[1]
src=trial(ARM)
rel.planning()
rel.prior.planning()
with patch.object(sys,'argv',['history',ARM]),patch.object(rel.prior.planning().base,'trial',lambda a:src):
    import inherited as live
assert live.src==src and live.arm==ARM
def compare():
    comp=live.rel.t.c.language.base.plan.compare10
    pin=lambda:dict(sha256=rel.SHA,bytes=rel.SIZE,build=rel.read('../../agent_v40.json')['build_commit'])
    with patch.object(comp.t,'trial',lambda a:src),patch.object(comp,'FINAL',ARM),patch.object(
        comp.o,'pin',pin),patch.object(comp.o,'SOURCE',BASE.encode()),patch.object(
        comp.o,'SHA',rel.SHA),patch.object(comp.o,'read',lambda _:rel.read('audit.json')):
        return comp.compare()

def test(k):
    if k=='compare':return compare()
    d=live.check(k)
    if k=='history':
        assert d['verified'] and d['checks']==rel.read('agent-tests.json')['groups'][k]['checks']
    else:assert d.get('equal'),(k,d)
    return d

if __name__=='__main__':
    assert __debug__ and Path.cwd()==rel.ROOT and len(src.encode())+89<900000
    order=live.rel.order()+list(live.rel.EXTRA)
    assert len(set(order))==len(order)==243
    # Start long groups early. Keep every expectation identical.
    order.insert(2,order.pop(order.index('review38')))
    order.insert(3,order.pop(order.index('judgment37')))
    with ProcessPoolExecutor(8) as pool:
        jobs={pool.submit(test,k):k for k in order}
        data={}
        for job in as_completed(jobs):
            k=jobs[job]
            try:data[k]=job.result()
            except Exception:
                import traceback
                print(k,traceback.format_exc(),flush=True)
                continue
            print(k,'ok',flush=True)
    assert len(data)==243
    (HERE/('inherited-'+ARM+'.json')).write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
