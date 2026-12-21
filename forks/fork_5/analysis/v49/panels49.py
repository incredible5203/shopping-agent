"""Replay the three generations of controls on each physical candidate."""
from pathlib import Path
import sys,lzma
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build49 import *
import panels48 as old
digests=old.digests

def packed(name):return json.loads(lzma.decompress((Q/(name+'.json.xz')).read_bytes()))
def expected():
    d=old.expected()
    x=dict(full=packed('full-ACR'),transfer=packed('holdout')[FINAL],visits=old.visits(read('../v49-plan/visits.json')[FINAL]))
    x.update(packed('duties')[FINAL])
    x.update(packed('answers')[FINAL])
    d.update({'study/'+k:v for k,v in x.items()})
    return d

def init(code,directory):
    global raw,store_directory
    raw=code
    store_directory=directory
    planning()
    old.init(code,directory)

@lru_cache(None)
def prepare():
    sys.path.insert(0,str(Q))
    import contrast49 as shopper, shop49 as design, answers49 as replies, duties49 as duties
    for mod in (shopper,design,replies,duties):mod.trial=lambda a:raw
    return shopper,replies,duties

@lru_cache(None)
def simulation():
    shopper=prepare()[0]
    shopper.init(store_directory)
    shopper.shop.f.store.trial=lambda a:raw
    return shopper

def panel(k):
    if not k.startswith('study/'):return old.panel(k)
    group=k[6:]
    shopper,replies,duties=prepare()
    if group in ('states','grants'):return duties.verify(FINAL)[group]
    if group in ('control','turns'):return replies.extract(FINAL)[group]
    if group=='full':return simulation().full(FINAL)
    if group=='transfer':return simulation().run(FINAL)
    assert group=='visits'
    return old.visits(simulation().visits(FINAL))

def replay(name,directory,cache=None):
    raw=source(name)
    assert raw==approved()
    init(raw,directory)
    want=expected()
    out={}
    if cache:
        cache=cache/SHA/name.replace('/','_')
        cache.mkdir(exist_ok=True,parents=True)
        for k,r in want.items():
            p=cache/(k.replace('/','_')+'.json')
            if p.exists():
                out[k]=json.loads(p.read_bytes())
                assert out[k]==r
    # Keep the instrumented checkout simulation separate from the dialogue harness.
    def family(k):
        if k.startswith('study/'):return 'study'
        if k=='basket/dispatch':return 'shopper'
        return 'catalog' if k.startswith('basket/') else 'prior'
    for mode in ('catalog','shopper','study','prior'):
        todo=sorted((k for k in want if k not in out and family(k)==mode),key=lambda k:-len(want[k]))
        if not todo:continue
        if mode=='prior':old.old.init(raw,directory)
        with ProcessPoolExecutor(4) as pool:
            jobs={pool.submit(panel,k):k for k in todo}
            for f in as_completed(jobs):
                k=jobs[f]
                d=json.loads(json.dumps(f.result()))
                assert d==want[k],(k,len(d))
                if cache:
                    p=cache/(k.replace('/','_')+'.json')
                    p.with_suffix('.tmp').write_text(json.dumps(d))
                    p.with_suffix('.tmp').replace(p)
                out[k]=d
                print(name,k,len(d),'ok',flush=True)
    assert out==want and source(name)==raw
    return digests(out)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    assert name in SOURCES[:2]
    data=replay(name,Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None)
    write(('agent' if name=='agent.py' else 'dist')+'-panels.json',dict(sha256=SHA,source=name,groups=data))
