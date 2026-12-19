"""Execute the full release in the offline store drivers on a named source or artifact."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build22 import *
import trace22,cross22,mixed20

GROUPS=tuple(t.schedule())+('overlap','repairs','repeat','surcharge','full','witness','notice','paid_changes')
assert len(set(GROUPS))==len(GROUPS)==80

def expected(k):
    if k=='notice':return t.read('notice.json')[FINAL]
    if k=='paid_changes':return t.read('reader22.json.xz')['waived'][k]
    return decision.saved(k)
def digest(k,d):return dict(records=len(d),digest=sha(encode(d).encode()))

def replay(task):
    name,k=task
    code=source(name)
    if k=='witness':
        with patch.object(trace22,'variant',lambda _:code):d=trace22.witnesses(FINAL)
    elif k=='notice':
        import exercise5
        d=exercise5.d.run(ex.load(code),'end/one-step')
    elif k=='paid_changes':d=t.reader22.panel(code,list(expected(k)))
    elif k=='overlap':d=t.shelves22.overlap(code)
    elif k=='repairs':d=cross22.repairs(code)
    elif k=='repeat':d=cross22.repairs(code,cross22.Repeat)
    elif k=='surcharge':d=t.reader22.extra(code)
    elif k=='full':d=mixed20.run(code)
    elif k=='compare':
        old=prior.source('agent_v21.py')
        with patch.object(t,'variant',lambda a:old if a=='v21' else code),patch.object(t,'pinned',predecessor):
            d=t.comparison(FINAL)
    else:d=t.test(code,k)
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
    heavy='history compare readers locks combined stress refresh sequence fees bill products shops quotes full'.split()
    return heavy+[k for k in GROUPS if k not in heavy]
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    keys=sys.argv[2:] or order()
    assert set(keys)<=set(GROUPS)
    rows=run(name,keys)
    if set(keys)==set(GROUPS):
        write(name.split('/')[0].replace('.py','')+'-tests.json',dict(sha256=SHA,source=name,groups=rows))
