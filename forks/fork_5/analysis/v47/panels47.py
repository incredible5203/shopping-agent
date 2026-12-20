"""Replay both simulator families independently on the physical candidate."""
from pathlib import Path
import sys,lzma,csv
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build47 import *
import panels46 as old

def packed(name):return json.loads(lzma.decompress((Q/(name+'.json.xz')).read_bytes()))
def expected():
    d=packed('other-NGJL')
    b=packed('bounded')
    assert len(d)==65 and len(b['groups'])==12 and b['source']==SHA
    d.update({'basket/'+k:v for k,v in b['groups'].items()})
    d['basket/visits']=[dict(order=k,**r) for k,rs in b['visits'].items() for r in rs]
    with (Q/'probes.csv').open() as f:d['basket/work']=[r for r in csv.DictReader(f) if r['arm']==FINAL]
    d['basket/observer']=packed('history')['evidence37'][FINAL]
    return d

def digests(d):
    return {k:dict(records=len(v),sha256=sha(json.dumps(v,sort_keys=True).encode())) for k,v in d.items()}

def init(code,directory):
    global raw,bound,probes,observer,market,design
    raw=code
    planning()
    sys.path.insert(0,str(Q))
    import bound47 as bound, probes47 as probes, history47 as observer, market47 as market, fresh47 as design
    for module in (bound,probes,observer,market,design):
        module.trial=lambda a:raw
    assert bound.FINAL==FINAL

def panel(k):
    if not k.startswith('basket/'):return old.panel(k)
    group=k[7:]
    if group=='observer':return observer.replay(FINAL,'evidence37')
    if group=='visits':
        visits=bound.again()
        return [dict(order=k,**r) for k,rs in visits.items() for r in rs]
    if group=='work':
        m=bound.driver.fresh(raw)
        return [{k:str(v) for k,v in probes.measure(m,FINAL,n,s).items()} for n in (6,12,13,24,48)
               for s in ('lower','same','split','all known','eligible')]
    return bound.work(group)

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
    for basket in (True,False):
        todo=sorted((k for k in want if k not in out and k.startswith('basket/')==basket),key=lambda k:-len(want[k]))
        if not todo:continue
        if not basket:old.init(raw,directory)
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
