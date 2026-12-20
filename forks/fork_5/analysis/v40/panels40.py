"""Replay all 1,733 records per file and the nested 24 causal traces."""
from pathlib import Path
import sys,csv,lzma,itertools
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build40 import *

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def expected():
    d={k[2:]:v for k,v in packed('panels.json.xz').items() if k.startswith('R/')}
    assert len(d)==11 and sum(map(len,d.values()))==925
    for name in ('wording','extra','authority'):
        with (Q/(name+'.csv')).open() as f:d[name]=[r for r in csv.DictReader(f) if r['arm']==FINAL]
    assert sum(map(len,d.values()))==1733
    d['causes']=packed('causes.json.xz')
    return d

def digests(d):
    return {k:dict(records=len(v),sha256=sha(json.dumps(v,sort_keys=True).encode())) for k,v in d.items()}

def init(code,directory):
    global transfer,scope,store,trials,extra,words,auth,trace,raw
    raw=code
    t=planning()
    transfer,scope,store=t.setup(directory)
    sys.path.insert(0,str(Q))
    for k in ('wording','transfer40','extra40','authority40','causes40'):sys.modules.pop(k,None)
    import transfer40 as trials,extra40 as extra,wording as words,authority40 as auth,causes40 as trace
    trials.transfer,trials.scope,trials.store=transfer,scope,store
    extra.scope=words.scope=trace.scope=scope
    extra.store=words.store=trace.store=store
    assert auth.e is extra
    original=t.trial
    def select(arm):
        return raw if arm==FINAL else original(arm)
    store.trial=trials.trial=select

def causes():
    trace.modules={k:store.load(k) for k in ('B',FINAL)}
    rows=[]
    for args in itertools.product(scope.products.PRODUCTS,range(2),range(2),range(2)):
        b,x=trace.one('B',*args)
        r,y=trace.one(FINAL,*args)
        n=next(i for i,(l,h) in enumerate(zip(x,y),1) if l!=h)
        assert b['stages'][0]==r['stages'][0]
        rows.append(dict(B=b,R=r,first=n,stage=x[n-1][0],after_stage=y[n-1][0]))
    return json.loads(json.dumps(rows))

def panel(k):
    if k=='causes':return causes()
    if k=='wording':rows=words.run(FINAL)
    elif k=='extra':rows=extra.run(FINAL)
    elif k=='authority':
        with patch.object(extra,'forms',auth.wording):rows=extra.run(FINAL)
    else:return trials.one((FINAL,k))
    return [{a:str(b) for a,b in r.items()} for r in rows]

def replay(name,directory,keys=None):
    raw=source(name)
    assert raw==approved()
    init(raw,directory)
    want=expected()
    out={}
    with ProcessPoolExecutor(4) as pool:
        jobs={pool.submit(panel,k):k for k in (keys or sorted(want,key=lambda k:-len(want[k])))}
        for f in as_completed(jobs):
            k=jobs[f]
            d=f.result()
            assert d==want[k],(k,len(d),next((i for i,(x,y) in enumerate(zip(d,want[k])) if x!=y),None))
            print(name,k,len(d),'ok',flush=True)
            out[k]=d
    assert raw==source(name)
    return digests(out)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    name=sys.argv[1]
    assert name in SOURCES[:2]
    data=replay(name,Path(sys.argv[2]),sys.argv[3:])
    if not sys.argv[3:]:
        assert data==digests(expected())
        write(('agent' if name=='agent.py' else 'dist')+'-panels.json',dict(sha256=SHA,source=name,groups=data))
