"""Factorial comparisons on identical frozen inputs. Keep deliberately unsafe controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market47 import *
FACTORS='B X N G J NG NJ GJ NGJ NZH NZJ'.split()
CONTROL='S D U T NSZ NSZH NSZTD'.split()
def cases():
    for g,tags in {'names38':'only alternate','limits38':'decimal tie tied hidden cheap pending pendingHidden wrongLine lowOther zeroCost active activeHidden'}.items():
        for k in sorted(original(g)):
            if k.split('/')[0] in tags.split():yield g,k
def keys(a):
    for g,k in cases():
        t=k.split('/')[0]
        if a in FACTORS and t not in ('only','decimal','tie','tied'):continue
        if a=='S' and t!='alternate':continue
        if a=='D' and g!='limits38':continue
        if a in ('NSZ','NSZH') and t not in ('only','alternate','decimal','tie','tied'):continue
        if a=='T' and t not in ('tie','tied','zeroCost','hidden','wrongLine','lowOther'):continue
        yield g,k
def run_arm(a):
    mod=driver.fresh(trial(a))
    d={}
    for g,k in keys(a):
        x=original(g)[k]
        y=driver.normalize(driver.one(mod,g,k))
        if a in ('X','B'):assert x==y
        d[g+'/'+k]=pair(g,k,x,y)
    print(a,len(d),Counter((v['before'],v['after']) for v in d.values() if v['changed']),flush=True)
    return d
if __name__=='__main__':
    original=lru_cache(None)(original)
    arms=FACTORS+CONTROL
    with ProcessPoolExecutor(4) as pool:
        write('matrix.json.xz',dict(zip(arms,pool.map(run_arm,arms))))
