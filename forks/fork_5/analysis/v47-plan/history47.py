"""Explain strict historical differences outside the main paired market panels."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from routes47 import *
import evidence37 as e37,extra37
CHECKS=('paths36','evidence36','paths37','extra37','evidence37','paths38','evidence38')
def replay(a,k):
    src=trial(a)
    if k=='evidence37':
        # The old observer asserts that every order matches XPSO, before returning.
        # Collect both sides independently with its unchanged instrumented one-case function.
        mod=driver.fresh(src)
        out={}
        for g,ids in e37.CASES.items():
            for i in ids:
                v,events=e37.inspect_case(mod,g,i)
                out[g+'/'+i]=dict(outcome=v['result'],actions=v['actions'],events=events)
        return driver.normalize(out)
    return driver.normalize(ex38.test(src,k))
def execute(k):
    d={}
    for a in ('B','NGJL'):
        d[a]=replay(a,k)
        print(k,a,ex38.digest(k,d[a]),flush=True)
    return d
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        out=dict(zip(CHECKS,pool.map(execute,CHECKS)))
    write('history.json.xz',out)
