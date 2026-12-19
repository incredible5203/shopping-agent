"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build23 import *
import trace23,terms23,pages23,limits23,extensions23

ADDED=('deadline','limits','sequence23','paths23','extended','page_text')
GROUPS=tuple(t.schedule())+ADDED
assert len(set(GROUPS))==len(GROUPS)==90

def expected(k):return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def test(code,k):
    if k=='deadline':return terms23.pressure(code)
    if k=='limits':return limits23.probe(code)
    if k=='page_text':return pages23.holdout(code)
    if k=='extended':
        with patch.object(extensions23,'variant',lambda _:code):return extensions23.run(FINAL)
    if k in ('paths23','sequence23'):
        with patch.object(trace23,'variant',lambda _:code):return trace23.execute(FINAL,k=='paths23')
    return t.test(code,k)

def replay(task):
    name,k=task
    code=source(name)
    if k=='compare':
        old=prior.source('agent_v22.py')
        with patch.object(t,'variant',lambda a:old if a=='v22' else code),patch.object(t,'pinned',predecessor):
            d=t.comparison(FINAL)
    else:d=test(code,k)
    d=normalize(d)
    old=expected(k)
    assert d==old,(k,list(release.retained.differences(old,d))[:4])
    assert source(name)==code
    return k,digest(k,d)

def run(name,keys):
    rows={}
    with ProcessPoolExecutor(max_workers=5) as pool:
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
    keys=sys.argv[2:] or order()
    assert set(keys)<=set(GROUPS)
    rows=run(name,keys)
    if set(keys)==set(GROUPS):
        write(name.split('/')[0].replace('.py','')+'-tests.json',dict(sha256=SHA,source=name,groups=rows))
