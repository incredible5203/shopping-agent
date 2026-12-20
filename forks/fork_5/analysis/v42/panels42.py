"""Replay each physical program through the same simulators and compare records before hashing."""
from pathlib import Path
import sys,csv,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build42 import *
import panels41 as old

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def rows(name):
    with (Q/name).open() as f:return list(csv.DictReader(f))

def expand(d):return [[k,i] for k in sorted(d) for i in d[k]]
def expected():
    d=packed('other-G.json.xz')
    r=packed('reading.json.xz')
    for k in ('turns','parsed'):d[k]=r[FINAL+'/'+k]
    for k in ('fresh','cost','conflict'):d[k]=packed(k+'.json.xz')[FINAL]
    d['two sends']=[x for x in rows('responses.csv') if x['arm']==FINAL]
    d['new cues']=[int(x[FINAL]) for x in rows('cues.csv')]
    d['visit sequence']=expand(read('../v42-plan/order.json')[FINAL])
    for k,v in packed('paths.json.xz').items():
        if k.startswith(FINAL+'/'):d['actions/'+k[2:]]=v
    return d

digests=old.digests

def init(code,directory):
    global raw,review,tests,t,store,reader,fresh,cost,answers,conflict,paths
    raw,review=code,directory
    tests=planning()
    old.init(code,directory)
    sys.path.insert(0,str(Q))
    import fresh42 as fresh,cost42 as cost,answers42 as answers,conflict42 as conflict,paths42 as paths
    store,t,reader=old.store,old.turns,old.reader
    prev=store.trial
    store.trial=lambda a:raw if a==FINAL else prev(a)
    for m in (fresh,answers,paths):m.t,m.reader,m.store=t,reader,store
    assert paths.margin.driver is t and conflict.c is cost and cost.f is fresh
    assert store.trial(FINAL)==store.trial(old.FINAL)==code

def panel(k):
    if k=='fresh':return fresh.group(FINAL)
    if k=='cost':return cost.group(FINAL)
    if k=='conflict':
        m=store.load(FINAL)
        return [cost.one(m,*case) for case in conflict.designs()]
    if k.startswith('actions/'):return paths.one((FINAL,k[8:]))
    if k=='visit sequence':return expand(fresh.order(FINAL))
    if k=='two sends':return [{s:str(v) for s,v in x.items()} for x in answers.run(FINAL)]
    if k=='new cues':
        m=store.load(FINAL)
        return [int(old.answers.send(m,x['text'])['status']=='crowded') for x in rows('cues.csv')]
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
