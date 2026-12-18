"""Re-run the same eleven checks with an in-memory source substitution only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from trial11 import trial
from concurrent.futures import ProcessPoolExecutor
def check(pair):
    arm,k=pair
    code=trial(arm)
    digest=sha(code.encode())
    with patch.object(build,'source',lambda _:code),patch.object(build,'SHA',digest):
        actual=ex.exercise(k,'agent.py')
        if k=='additional':
            expected=dict(read('../v10/additional.json'),sha256=digest)
            assert plan.d.e.normalized(actual)==expected
    print(arm,k,'matched',flush=True)
    return k,prior.digest(actual)
def run(arm,n=4):
    with ProcessPoolExecutor(max_workers=n) as pool:
        return dict(pool.map(check,[(arm,k) for k in ex.SUITES]))
def compare(arm):
    c=plan.compare10
    with patch.object(c.t,'trial',lambda _:trial(arm)),patch.object(c,'FINAL',arm),patch.object(c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(c.o,'read',lambda _:read('../v10/audit.json')):
        return c.compare()
if __name__=='__main__':
    assert __debug__
    arm=sys.argv[1]
    result=run(arm)
    write('preserved-guide.json' if 'G' in arm else 'preserved.json',dict(arm=arm,checks=result,comparison=compare(arm)))
