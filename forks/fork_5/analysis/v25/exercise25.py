"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build25 import *
import judges25

GROUPS=tuple(t.runs.GROUPS)+t.NEW+('paths25','judges')
assert len(set(GROUPS))==len(GROUPS)==107

def expected(k):return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def test(code,k):
    with patch.object(t,'variant',lambda _:code):
        if k=='judges':
            a=t.fresh(code)
            return {f'{label}/{vote}/{int(two)}':judges25.one(a,label,vote,two)
                    for label in judges25.CASES for vote in judges25.CHECKS for two in (False,True)}
        return t.test(FINAL,k)

def replay(task):
    name,k=task
    code=source(name)
    if k=='compare':
        old=prior.source('agent_v24.py')
        with patch.object(t,'variant',lambda a:old if a=='v24' else code),patch.object(t,'pinned',predecessor):
            d=t.comparison(FINAL)
    else:d=test(code,k)
    d=normalize(d)
    old=expected(k)
    assert d==old,(k,list(release.retained.differences(old,d))[:4])
    assert source(name)==code
    return k,digest(k,d)

def run(name,keys):
    rows={}
    with ProcessPoolExecutor(max_workers=4) as pool:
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
