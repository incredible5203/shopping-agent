"""Replay each physical program through the same simulators and compare records before hashing."""
from pathlib import Path
import sys,csv,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build44 import *
import panels43 as old

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def rows(name):
    with (Q/name).open() as f:return list(csv.DictReader(f))

def expand(sequences):return [[j,i] for j,seq in enumerate(sequences) for i in seq]
def expected():
    d=packed('other-QLRS.json.xz')
    d['stop/orders']=packed('orders.json.xz')[FINAL]
    for k,v in packed('fields.json.xz')[FINAL].items():d['stop/'+k]=v
    d['stop/visits']=expand(read('../v44-plan/visits.json')[FINAL])
    d['stop/twins']=packed('twins.json.xz')
    d['stop/probe']=packed('probe.json.xz')
    d['stop/visible']=rows('visible.csv')
    return d

digests=old.digests

def init(code,directory):
    global raw,review,tests,t,store,reader,sim,state,probe,again,visible
    raw,review=code,directory
    tests=planning()
    old.init(code,directory)
    sys.path.insert(0,str(Q))
    import orders44 as sim,fields44 as state,confirm44 as probe,replay44 as again
    with patch.object(sys,'argv',['visible',str(directory)]):
        import visible44 as visible
    store,t,reader=old.store,old.t,old.reader
    prev=store.trial
    store.trial=lambda a:raw if a==FINAL else prev(a)
    sim.t,sim.reader,sim.store=t,reader,store
    assert probe.sim is sim and store.trial(FINAL)==store.trial(old.FINAL)==code

def panel(k):
    if k=='new/cold':return again.cold(raw)
    if k=='stop/orders':return sim.group(FINAL)
    if k=='stop/visits':return expand(sim.visits(FINAL))
    if k=='stop/visible':
        with patch.object(visible,'trial',lambda a:raw if a==FINAL else tests.trial(a)):
            return [{s:str(v) for s,v in x.items()} for x in visible.build()]
    if k=='stop/probe':return probe.probe(FINAL)
    if k=='stop/twins':
        m=ex.load(raw)
        return {str(i):sim.play(m,('settlement',c[1],'quoted control',*c[3:]))
                for i,c in enumerate(sim.cases()) if c[0]=='scope' and c[2]=='quote' and c[4]!='split'}
    if k=='stop/states':
        m=ex.load(raw)
        return [state.one(m,d) for d in state.cases()]
    if k=='stop/duties':return list(state.duties(ex.load(raw)))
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
