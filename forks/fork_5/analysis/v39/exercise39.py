"""Run physical source and distribution separately through the pinned plan checks."""
from pathlib import Path
import sys, csv, lzma, json
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build39 import *

def expected():
    return read('../v39-plan/after-v38/inherited-K.json')

def run(name,keys=None):
    raw=source(name)
    assert raw==approved()
    base=planning().base
    with patch.object(sys,'argv',['inherited',FINAL]),patch.object(base,'trial',lambda arm:raw):
        import inherited as live
    live.src=raw
    wanted=expected()
    order=keys or (live.rel.order()+list(live.rel.EXTRA))
    assert set(order)<=wanted.keys() and len(wanted)==243
    result={}
    with ProcessPoolExecutor(6) as pool:
        jobs={pool.submit(live.check,k):k for k in order}
        for f in as_completed(jobs):
            k=jobs[f]
            actual=json.loads(json.dumps(f.result()))
            assert actual==wanted[k],(k,actual,wanted[k])
            result[k]=actual
            print(name,k,'ok',flush=True)
    assert source(name)==raw
    return result

def panel_expected():
    p=json.loads(lzma.decompress((S/'panels.json.xz').read_bytes()))
    with (S/'scope.csv').open() as f:
        p['scope']=[r for r in csv.DictReader(f) if r['arm']==FINAL]
    assert sum(map(len,p.values()))==925 and len(p['scope'])==384
    return p

def panel_digest(data):
    return {k:dict(records=len(r),sha256=sha(json.dumps(r,sort_keys=True).encode())) for k,r in data.items()}

def panels(name,directory):
    raw=source(name)
    assert raw==approved()
    # Older release drivers import unrelated modules with the same short names.
    for mod in 'transfer scope store fresh challenge products focus pressure consent width harness'.split():
        sys.modules.pop(mod,None)
    sys.path[:0]=[str(S),str(Q)]
    with patch.object(sys,'argv',['panels',str(directory)]):
        import transfer,scope,store
    assert Path(transfer.__file__)==S/'transfer.py' and Path(scope.__file__)==S/'scope.py'
    assert Path(store.__file__)==Q/'store.py'
    wanted=panel_expected()
    with patch.object(store,'trial',lambda a:raw if a==FINAL else planning().trial(a)):
        with ProcessPoolExecutor(3) as pool:
            jobs={pool.submit(transfer.replay,k):k for k in wanted if k!='scope'}
            jobs[pool.submit(scope.group,FINAL)]='scope'
            for f in as_completed(jobs):
                k=jobs[f]
                rows=[{a:str(b) for a,b in x.items()} for x in f.result()]
                assert rows==wanted[k],(k,len(rows),len(wanted[k]))
                print(name,k,len(rows),flush=True)
    assert source(name)==raw
    return panel_digest(wanted)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    assert name in SOURCES[:2]
    suffix='agent' if name=='agent.py' else 'dist'
    if sys.argv[2:3]==['--panels']:
        data=panels(name,Path(sys.argv[3]))
        write(suffix+'-panels.json',dict(sha256=SHA,source=name,groups=data))
    else:
        data=run(name,sys.argv[2:])
        if not sys.argv[2:]:
            assert data==expected()
            write(suffix+'-tests.json',dict(sha256=SHA,source=name,groups=data))
