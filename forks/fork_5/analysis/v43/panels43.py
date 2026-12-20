"""Replay each physical program through the same simulators and compare records before hashing."""
from pathlib import Path
import sys,csv,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build43 import *
import panels42 as old

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def rows(name):
    with (Q/name).open() as f:return list(csv.DictReader(f))

def expand(d):return [[k,i] for k in sorted(d) for i in d[k]]
def expected():
    d=packed('other-TRVJ.json.xz')
    r=packed('reading.json.xz')
    for k in ('turns','parsed'):d[k]=r[FINAL+'/'+k]
    for k in ('products','language','cases','stop'):d['new/'+k]=packed(k+'.json.xz')[FINAL]
    d['new/visits']=expand(read('../v43-plan/visits.json')[FINAL])
    d['new/trace']=r[FINAL+'/trace']
    d['new/cold']=[x for x in rows('cold.csv') if x['arm']==FINAL]
    return d

digests=old.digests

def init(code,directory):
    global raw,review,tests,t,store,reader,products,language,cases,stop,again,cold
    raw,review=code,directory
    tests=planning()
    old.init(code,directory)
    sys.path.insert(0,str(Q))
    import products43 as products,language43 as language,cases43 as cases,stop43 as stop,replay43 as again,cold43 as cold
    store,t,reader=old.store,old.t,old.reader
    prev=store.trial
    store.trial=lambda a:raw if a==FINAL else prev(a)
    for m in (products,stop,again):m.t,m.reader,m.store=t,reader,store
    assert language.p is products and store.trial(FINAL)==store.trial(old.FINAL)==code

def panel(k):
    if k=='new/products':return products.group(FINAL)
    if k=='new/language':return language.group(FINAL)
    if k=='new/stop':return stop.group(FINAL)
    if k=='new/visits':return expand(products.order(FINAL))
    if k=='new/trace':return again.trace(FINAL)
    if k=='new/cases':
        m=ex.load(raw)
        return [cases.one(m,d) for d in cases.designs()]
    if k=='new/cold':
        with patch.object(cold,'trial',lambda a:raw):
            return [{s:str(v) for s,v in x.items()} for x in cold.build() if x['arm']==FINAL]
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
