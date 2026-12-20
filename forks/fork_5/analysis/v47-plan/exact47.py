"""Retain each complete changed cart and the original probes, including discrepancies."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from routes47 import *
def collect():
    edits={}
    changes=packed('chosen.json.xz')['NGJ']
    mod=driver.fresh(trial('NGJ'))
    for g,d in changes.items():
        for k,r in d.items():
            if not r['changed']:continue
            v=driver.normalize(driver.one(mod,g,k))
            assert r==pair(g,k,original(g)[k],v)
            edits[g+'/'+k]=v
    assert len(edits)==80
    write('edits.json.xz',edits)
    d={}
    for a in ('B','NGJ'):
        d[a]=driver.normalize(ex38.test(trial(a),'evidence38'))
        print(a,ex38.digest('evidence38',d[a]),flush=True)
    write('events.json.xz',d)
    print('different events',[k for k in d['B'] if d['B'][k]!=d['NGJ'][k]],flush=True)
if __name__=='__main__':collect()
