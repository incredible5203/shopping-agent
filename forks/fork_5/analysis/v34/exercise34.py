"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build34 import *
import evidence34,contrast34,boundary34,flat34

GROUPS=t.PREVIOUS+t.NEW+('paths34',)
assert len(set(GROUPS))==len(GROUPS)==188

EXTRA=('evidence34','late434','revise34','boundary34','flat34')
def expected(k):
    if k=='evidence34':return t.read('evidence.json.xz')[FINAL]
    if k in EXTRA:return t.read('cross/'+k[:-2]+'-'+FINAL+'.json.xz')
    return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def test(code,k):
    with patch.object(t,'variant',lambda _:code):
        if k in EXTRA:
            if k=='evidence34':
                with patch.object(evidence34,'variant',lambda _:code):return evidence34.study(FINAL)
            if k in ('boundary34','flat34'):
                driver=boundary34 if k=='boundary34' else flat34
                with patch.object(driver,'variant',lambda _:code):return driver.run(FINAL)
            with patch.object(contrast34,'variant',lambda _:code):return contrast34.run(FINAL,k[:-2])
        return t.test(FINAL,k)

def replay(task):
    name,k=task
    code=source(name)
    if k=='compare':
        old=prior.source('agent_v33.py')
        with patch.object(t,'variant',lambda a:old if a=='v33' else code),patch.object(t,'pinned',predecessor):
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
