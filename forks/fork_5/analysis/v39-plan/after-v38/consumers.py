"""Diagnostic probes at independent points. No write to the release or its controls."""
from pathlib import Path
import sys, json, lzma, itertools
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bounded import HERE,base,trial
sys.path.insert(0,str(HERE.parents[1]/'v38-plan'))
import verify38 as v
import trial38 as driver,contrast38 as cross,supplement38 as risks
from collections import Counter

def source(arm):
    s=trial('W' if 'W' in arm else 'X')
    if 'R' in arm:
        s=base.sub(s,'if self.ranked:fits=[i for i in fits if not self.property_conflict(i)]','fits=[i for i in fits if not self.property_conflict(i,True)]')
    if 'E' in arm:
        s=base.sub(s,'i not in self.suggested_edits) and self.property_conflict(i):','i not in self.suggested_edits) and self.property_conflict(i,True):')
    if 'C' in arm:
        s=base.sub(s,'if any(self.property_conflict(i) for i in view[0])','if any(self.property_conflict(i,True) for i in view[0])')
    return s
ARMS=['R','E','C','REC','WREC']
GROUPS=(*driver.PANELS,'single','double','review')
def run(pair):
    a,g=pair
    ctrl=driver.get('XWPG',g) if g in driver.PANELS else driver.read('cross/'+g+'-XWPG.json.xz')
    mod=driver.fresh(source(a))
    one=driver.one if g in driver.PANELS else cross.one
    records={}
    for k,x in ctrl.items():
        y=driver.normalize(one(mod,g,k))
        v.stable(x,y)
        assert y['paid']<=48855 and len(y['terminal'])<=1 and y['steps']<=y['limit']
        records[k]=dict(before=x['result'],after=y['result'],old=x['actual'],new=y['actual'],flags=sorted(risks.risk(x,y)),
            changed=x['actions']!=y['actions'],first=v.change(x,y),inserted=y['inserted'],cart=y['cart'],bad_edit=y['bad_edit'],
            contacts=y['contacts'],bad_contact=y['bad_contact'],unproven=y['unproven_payment'],fees=y['fees'],
            votes=len(y['votes']),terminal=y['terminal'],steps=y['steps'],calls=y['requests'],micro=y['paid'],
            delta=[y[j]-x[j] for j in ('steps','requests','paid')],action_digest=base.sha(driver.encode(y['actions']).encode())[:20])
    print(a,g,len(records),Counter(z['after'] for z in records.values()),Counter(f for z in records.values() for f in z['flags']),flush=True)
    return records
if __name__=='__main__':
    assert __debug__ and Path.cwd()==driver.ROOT
    pairs=list(itertools.product(ARMS,GROUPS))
    with ProcessPoolExecutor(4) as pool:
        data={a+'/'+g:d for (a,g),d in zip(pairs,pool.map(run,pairs))}
    (HERE/'consumers.json.xz').write_bytes(lzma.compress(json.dumps(data,sort_keys=True).encode()))
