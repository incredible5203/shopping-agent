"""Replay both simulator families independently on the physical candidate."""
from pathlib import Path
import sys,lzma,csv
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build48 import *
import panels46 as old

def packed(name):return json.loads(lzma.decompress((Q/(name+'.json.xz')).read_bytes()))
def visits(data):
    return [dict(order=k,**r) for k,rs in sorted(data.items()) for r in rs]

def expected():
    d=packed('other-HKFYO')
    b=packed('confirmed')
    assert len(d)==65 and len(b['groups'])==9 and b['source']==SHA
    x=dict(b['groups'],observer=b['observer'],effort=b['effort'])
    x['new']={k:v[FINAL] for k,v in packed('new').items()}
    x['short']=packed('short')[FINAL]
    x['visits']=visits(read('../v48-plan/visits.json')[FINAL])
    x.update(packed('safety')[FINAL])
    x['dispatch']=packed('dispatch')[FINAL]
    d.update({'basket/'+k:v for k,v in x.items()})
    return d

def digests(d):
    return {k:dict(records=len(v),sha256=sha(json.dumps(v,sort_keys=True).encode())) for k,v in d.items()}

def init(code,directory):
    global raw,confirm,market,design,limits,safety,dispatch,store_directory
    raw=code
    store_directory=directory
    planning()
    sys.path.insert(0,str(Q))
    import confirm48 as confirm, market48 as market, new48 as design, limits48 as limits
    import safety48 as safety, dispatch48 as dispatch
    for module in (confirm,market,design,limits,safety,dispatch):
        module.trial=lambda a:raw
    assert confirm.FINAL==FINAL
    market.controls()

def panel(k):
    if not k.startswith('basket/'):return old.panel(k)
    group=k[7:]
    if group in ('observer','effort'):return confirm.extra()[group]
    if group=='visits':return visits(design.visits()[FINAL])
    if group=='new':
        m=market.driver.fresh(raw)
        return {design.case(c):design.play(m,c) for c in design.designs()}
    if group=='short':return limits.test(FINAL)
    if group in ('states','grants','turns','duties'):return safety.compare(FINAL)[group]
    if group=='dispatch':
        f=dispatch.shop.f
        f.t,f.reader,f.store=dispatch.setup(store_directory)
        f.store.trial=lambda a:raw
        return dispatch.run(FINAL)
    return confirm.confirm(group)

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
        if k=='basket/dispatch':return 'shopper'
        return 'catalog' if k.startswith('basket/') else 'prior'
    for mode in ('catalog','shopper','prior'):
        todo=sorted((k for k in want if k not in out and family(k)==mode),key=lambda k:-len(want[k]))
        if not todo:continue
        if mode=='prior':old.init(raw,directory)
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
