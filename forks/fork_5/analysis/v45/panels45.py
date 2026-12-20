"""Replay each physical program through the same simulators and compare records before hashing."""
from pathlib import Path
import sys,csv,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build45 import *
import panels44 as old

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def rows(name):
    with (Q/name).open() as f:return list(csv.DictReader(f))

def expand(sequences):return [[j,i] for j,seq in enumerate(sequences) for i in seq]
def expected():
    d=packed('other-AGSCRTVN.json.xz')
    d['late/orders']=packed('orders.json.xz')[FINAL]
    for k,v in packed('fields.json.xz')[FINAL].items():d['late/'+k]=v
    d['late/visits']=expand(read('../v45-plan/visits.json')[FINAL])
    d['late/path']=[r for r in rows('path.csv') if r['arm']==FINAL]
    d['late/visible']=rows('visible.csv')
    return d

digests=old.digests

def init(code,directory):
    global raw,tests,sim,state,path,visible
    raw=code
    tests=planning()
    old.init(code,directory)
    sys.path.insert(0,str(Q))
    import orders45 as sim,fields45 as state,path45 as path
    with patch.object(sys,'argv',['visible',str(directory)]):
        import visible45 as visible
    prev=old.store.trial
    old.store.trial=lambda a:raw if a==FINAL else prev(a)
    assert sim.sim is old.sim and old.store.trial(FINAL)==old.store.trial(old.FINAL)==code

def string_rows(rs):return [{s:str(v) for s,v in x.items()} for x in rs]
def panel(k):
    if k=='late/orders':return sim.group(FINAL)
    if k=='late/visits':return expand(sim.visits(FINAL))
    if k=='late/visible':
        with patch.object(visible,'trial',lambda a:raw if a==FINAL else tests.trial(a)):
            return string_rows(visible.build())
    if k=='late/path':
        m=ex.load(raw)
        return string_rows(dict(arm=FINAL,**path.one(m,(r['case'],1+int(r['available']),bool(int(r['previous'])))))
                           for r in rows('path.csv') if r['arm']==FINAL)
    if k.startswith('late/'):
        run={'signals':state.controls,'receipts':state.receipts,'changes':state.changes}[k[5:]]
        return list(run(ex.load(raw)))
    return old.panel(k)

def replay(name,directory,keys=None):
    raw=source(name)
    assert raw==approved()
    init(raw,directory)
    want=expected()
    out={}
    schedule=sorted(want,key=lambda k:-(want[k]['records'] if k.startswith('basket/') else len(want[k])))
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(panel,k):k for k in (keys or schedule)}
        for f in as_completed(jobs):
            k=jobs[f]
            if f.exception():print(k,repr(f.exception()),flush=True)
            d=json.loads(json.dumps(f.result()))
            assert d==want[k],(k,len(d),next((i for i,(x,y) in enumerate(zip(d,want[k])) if x!=y),None))
            print(name,k,len(d),'ok',flush=True)
            out[k]=d
    assert source(name)==raw
    return digests(out)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    assert name in SOURCES[:2]
    data=replay(name,Path(sys.argv[2]),sys.argv[3:])
    if not sys.argv[3:]:
        assert data==digests(expected())
        write(('agent' if name=='agent.py' else 'dist')+'-panels.json',dict(sha256=SHA,source=name,groups=data))
