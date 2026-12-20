"""Replay each physical program through the same simulators and compare records before hashing."""
from pathlib import Path
import sys,csv,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build46 import *
import panels45 as old

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def rows(name):
    with (Q/name).open() as f:return list(csv.DictReader(f))

def expand(sequences):return [[j,i] for j,seq in enumerate(sequences) for i in seq]
def expected():
    d=packed('other-'+FINAL+'.json.xz')
    d['field/orders']=packed('orders.json.xz')[FINAL]
    for k,v in packed('states.json.xz')[FINAL].items():d['field/'+k]=v
    d['field/terms']=packed('terms.json.xz')[FINAL]
    d['field/visits']=expand(read('../v46-plan/visits.json')[FINAL])
    d['field/visible']=rows('visible.csv')
    d['field/twins']=[r for pair in packed('twins.json.xz')['keep']['records'] for r in pair]
    for k,v in packed('contrast.json.xz')[FINAL].items():d['field/'+k]=v
    d['field/limited']=[r for r in rows('limited.csv') if r['arm']==FINAL[:-1]]
    return d

digests=old.digests

def init(code,directory):
    global raw,tests,sim,state,terms,visible,twins,contrast,depth,store
    raw=code
    tests=planning()
    old.init(code,directory)
    sys.path.insert(0,str(Q))
    import orders46 as sim,cases46 as state,terms46 as terms,twins46 as twins,contrast46 as contrast,limited46 as depth
    with patch.object(sys,'argv',['visible',str(directory)]):
        import visible46 as visible
    store=old.old.store
    prev=store.trial
    store.trial=lambda a:raw if a==FINAL else prev(a)
    sim.f.t,sim.f.reader,sim.f.store=old.old.t,old.old.reader,store
    assert store.trial(FINAL)==store.trial(old.FINAL)==code

def panel(k):
    if k=='field/orders':return sim.group(FINAL)
    if k=='field/visits':return expand(sim.visits(FINAL))
    if k=='field/visible':
        with patch.object(visible,'trial',lambda a:raw if a==FINAL else tests.trial(a)):
            return old.string_rows(visible.build())
    if not k.startswith('field/'):return old.panel(k)
    m=store.load(FINAL) if k in ('field/timing','field/conflict','field/twins','field/limited') else ex.load(raw)
    if k=='field/twins':return [twins.one(m,c,w) for c in twins.design() for w in ('stated','color')]
    if k=='field/limited':return old.string_rows(depth.measure(m,FINAL[:-1],c) for c in depth.design())
    key=k[6:]
    if key in ('conflict','timing'):return contrast.prior(m,key)
    cases,run={'conflicts':(state.conflicts,state.one),'requests':(state.requests,state.question),
               'procedures':(state.procedures,state.procedure),'terms':(terms.design,terms.probe)}[key]
    return [run(m,c) for c in cases()]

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
