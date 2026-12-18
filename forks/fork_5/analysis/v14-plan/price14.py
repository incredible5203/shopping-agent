"""Partial, complete, ignored and resumed search histories with the original independent shop grader."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants14 import *
PILOT={'price':['v13','P','PS','PSW','PSWV'],'prefix':['v13','PS','PSW'],'resume':['v13','PSW'],
       'ignore':['v13','PS','PSWV'],'gap':['v13','PSW'],'good':['v13','PSW'],'lost':['v13','PSW']}
def job(task):
    driver,arm=task
    a=ex.load(variant(arm))
    data={}
    for c in p.panel.schedule():
        for kind,ids in panel.propose(c,driver):
            r=panel.run(a,c,ids,kind,driver)
            data[c['task']+'/'+kind]=r
    print(driver,arm,len(data),dict(Counter(r['result'] for r in data.values())),sum(r['hints'] for r in data.values()),sum(r['bad'] for r in data.values()),sum(r['notices'] for r in data.values()),flush=True)
    return task,normalize(data)
def run(tests,workers=5):
    out={k:{} for k in tests}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for (driver,arm),data in pool.map(job,[(k,a) for k,v in tests.items() for a in v]):
            out[driver][arm]=data
    return out
if __name__=='__main__':
    assert __debug__
    write('price.json.xz',run(PILOT))
