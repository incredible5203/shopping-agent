"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build35 import *
import evidence35,contrast35,additional35,implicit35,carry35

GROUPS=t.PREVIOUS+t.NEW+('paths35',)
assert len(set(GROUPS))==len(GROUPS)==199

EXTRA=('evidence35','single35','double35','judgment35','extra35','implicit35','short35','carry35')
def expected(k):
    if k=='evidence35':return t.read('evidence.json.xz')[FINAL]
    if k=='carry35':return t.read('carry.json')[FINAL]
    if k in EXTRA:return t.read('cross/'+k[:-2]+'-'+FINAL+'.json.xz')
    return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def test(code,k):
    with patch.object(t,'variant',lambda _:code):
        if k not in EXTRA:return t.test(FINAL,k)
        driver={'evidence35':evidence35,'extra35':additional35,'implicit35':implicit35,
                'short35':implicit35,'carry35':carry35}.get(k,contrast35)
        with patch.object(driver,'variant',lambda _:code):
            if driver is evidence35:return driver.study(FINAL)
            if driver is carry35:return driver.inspect(FINAL)
            if driver is additional35:return driver.run(FINAL)
            if driver is implicit35:return driver.run(FINAL,k=='short35')
            return driver.run(FINAL,k[:-2])

def replay(task):
    name,k=task
    code=source(name)
    if k=='compare':
        old=prior.source('agent_v34.py')
        with patch.object(t,'variant',lambda a:old if a=='v34' else code),patch.object(t,'pinned',predecessor):
            d=t.comparison(FINAL)
    else:d=test(code,k)
    d=normalize(d)
    old=expected(k)
    assert d==old,(k,list(release.retained.differences(old,d))[:4])
    assert source(name)==code
    return k,digest(k,d)

def run(name,keys):
    rows={}
    with ProcessPoolExecutor(max_workers=6) as pool:
        jobs=[pool.submit(replay,(name,k)) for k in keys]
        for j in as_completed(jobs):
            k,rec=j.result()
            rows[k]=rec
            print(name,k,rec['digest'][:12],flush=True)
    return rows

def order():
    heavy='history compare readers terms pages deadline sequence23 locks combined stress refresh sequence fees bill products shops quotes full'.split()
    return heavy+[k for k in GROUPS if k not in heavy]
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    keys=sys.argv[2:] or order()+list(EXTRA)
    assert set(keys)<=set(GROUPS+EXTRA)
    rows=run(name,keys)
    if set(keys)==set(GROUPS+EXTRA):
        write(name.split('/')[0].replace('.py','')+'-tests.json',dict(sha256=SHA,source=name,groups=rows))
