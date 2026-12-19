"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build27 import *
import cart27,quotes27

GROUPS=tuple(t.runs.GROUPS)+t.NEW+('paths27',)
assert len(set(GROUPS))==len(GROUPS)==122

EXTRA=('quotes27','cart27')
def expected(k):
    if k=='quotes27':return decision.qdata(FINAL)
    if k=='cart27':return t.read('cart.json')[FINAL]
    return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def test(code,k):
    if k=='quotes27':return quotes27.run(t.fresh(code))
    if k=='cart27':
        a=t.fresh(code)
        rows={}
        for label in expected(k):
            g,key=label.split('/',1)
            row,events=cart27.inspect_case(a,g,key)
            assert row==expected(g)[key]
            rows[label]=dict(outcome=row['result'],cart=row['cart'],writes=events)
        return rows
    with patch.object(t,'variant',lambda _:code):
        return t.test(FINAL,k)

def replay(task):
    name,k=task
    code=source(name)
    if k=='compare':
        old=prior.source('agent_v26.py')
        with patch.object(t,'variant',lambda a:old if a=='v26' else code),patch.object(t,'pinned',predecessor):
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
    keys=sys.argv[2:] or order()+list(EXTRA)
    assert set(keys)<=set(GROUPS+EXTRA)
    rows=run(name,keys)
    if set(keys)==set(GROUPS+EXTRA):
        write(name.split('/')[0].replace('.py','')+'-tests.json',dict(sha256=SHA,source=name,groups=rows))
