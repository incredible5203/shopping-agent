"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build38 import *
import evidence38,contrast38

GROUPS=t.PREVIOUS+t.NEW+('paths38',)
assert len(set(GROUPS))==len(GROUPS)==238

EXTRA=('evidence38',*(g+'38' for g in contrast38.POLICIES))
def expected(k):
    if k=='evidence38':return t.read('evidence.json.xz')[FINAL]
    if k in EXTRA:return t.read('cross/'+k[:-2]+'-'+FINAL+'.json.xz')
    return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def test(code,k):
    with patch.object(t,'variant',lambda _:code):
        if k not in EXTRA:return t.test(FINAL,k)
        driver=evidence38 if k=='evidence38' else contrast38
        with patch.object(driver,'variant',lambda _:code):
            if driver is evidence38:return driver.study(FINAL)
            return driver.run(FINAL,k[:-2])

def replay(task):
    name,k=task
    code=source(name)
    if k=='compare':
        old=prior.source('agent_v37.py')
        with patch.object(t,'variant',lambda a:old if a=='v37' else code),patch.object(t,'pinned',predecessor):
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
            print(name,k,rec['digest'],rec['records'],flush=True)
    return rows

def order():
    heavy='history compare paths38 order38 stock38 names38 prices38 limits38 planner38 readers terms pages deadline sequence23 locks combined stress refresh sequence fees bill products shops quotes full'.split()
    assert set(heavy)<=set(GROUPS) and len(heavy)==len(set(heavy))
    return heavy+[k for k in GROUPS if k not in heavy]
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    keys=sys.argv[2:] or order()+list(EXTRA)
    assert len(set(keys))==len(keys) and set(keys)<=set(GROUPS+EXTRA)
    rows=run(name,keys)
    if set(keys)==set(GROUPS+EXTRA):
        write(name.split('/')[0].replace('.py','')+'-tests.json',dict(sha256=SHA,source=name,groups=rows))
