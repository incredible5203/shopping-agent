"""Replay complete orders against the unmodified inventories and hidden graders."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial47 import *
import trial38 as driver,contrast38 as cross,supplement38 as risks,verify38 as verify,stores38 as st
GROUPS=(*driver.PANELS,'single','double','review')
def original(g):
    return driver.get('XWPG',g) if g in driver.PANELS else driver.read('cross/'+g+'-XWPG.json.xz')
def digest(r):return sha(json.dumps(r,sort_keys=True).encode())
def pair(g,k,x,y):
    verify.stable(x,y)
    assert y['paid']<=48855 and len(y['terminal'])<=1 and y['steps']<=y['limit']
    flags=sorted(risks.risk(x,y))
    return dict(group=g,case=k,before=x['result'],after=y['result'],old=x['actual'],new=y['actual'],flags=flags,
        changed=x!=y,first=verify.change(x,y),inserted=y['inserted'],cart=y['cart'],bad_edit=y['bad_edit'],
        contacts=y['contacts'],bad_contact=y['bad_contact'],unproven=y['unproven_payment'],fees=y['fees'],
        steps=y['steps']-x['steps'],calls=y['requests']-x['requests'],cost=y['paid']-x['paid'],messages=len(y['contacts'])-len(x['contacts']),
        control=digest(x),candidate=digest(y))
def run(job):
    a,g,screen=job
    ctrl=original(g)
    mod=driver.fresh(trial(a))
    one=driver.one if g in driver.PANELS else cross.one
    records={}
    for k,x in ctrl.items():
        if screen and k.split('/')[0] not in 'only alternate tie tied decimal pending pendingHidden wrongLine lowOther zeroCost hidden cheap active activeHidden'.split():continue
        y=driver.normalize(one(mod,g,k))
        if a in ('B','X'):assert x==y,(a,g,k)
        records[k]=pair(g,k,x,y)
    return records
def collect(arms,screen=False):
    data={a:{} for a in arms}
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(run,(a,g,screen)):(a,g) for a in arms for g in (('names38','limits38') if screen else GROUPS)}
        for f in as_completed(jobs):
            a,g=jobs[f]
            d=data[a][g]=f.result()
            print(a,g,len(d),Counter((k.split('/')[0],r['before'],r['after']) for k,r in d.items() if r['changed']),flush=True)
    return data
if __name__=='__main__':
    screen='--screen' in sys.argv
    d=collect([a for a in sys.argv[2:] if a!='--screen'] or ARMS,screen)
    write(sys.argv[1]+'.json.xz',d)
