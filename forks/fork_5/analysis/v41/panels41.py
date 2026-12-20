"""Inject the named release bytes into each prior driver. Compare full records before hashing."""
from pathlib import Path
import sys, csv, lzma, itertools, contextlib
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build41 import *
import panels40 as old

def packed(name):return json.loads(lzma.decompress((Q/name).read_bytes()))
def rows(name):
    with (Q/name).open() as f:return list(csv.DictReader(f))

def expected():
    d={k[2:]:v for k,v in packed('replay.json.xz').items() if k.startswith('Y/')}
    assert d==old.expected()
    d['turns']=packed('extra-turns.json.xz')[FINAL]
    d['parsed']=packed('reader.json.xz')[FINAL]
    d['margin']=packed('margin.json.xz')[FINAL]
    d['further']={k:v for k,v in packed('opening.json.xz')[FINAL]['rows'].items() if k.startswith('further-')}
    d['deliveries']=[r for r in packed('delivery.json.xz') if r['arm']==FINAL]
    d['visits']=[r for r in rows('visits.csv') if r['arm']==FINAL]
    d['responses']=[r for r in rows('responses.csv') if r['arm']==FINAL]
    d['phrases']=[r[FINAL] for r in rows('wording.csv')]
    d['archived']=[r[FINAL] for r in rows('vocabulary.csv')]
    for k,v in read('../v41-plan/cart.json').items():
        if k.startswith('Y/'):d['basket/'+k[2:]]=v
    return d

def digests(d):
    return {k:v if k.startswith('basket/') else dict(records=len(v),sha256=sha(json.dumps(v,sort_keys=True).encode())) for k,v in d.items()}

def init(code,directory):
    global tests,turns,answers,margin,reader,opening,delivery,visits,cart,words,field,store,raw,review
    raw,review=code,directory
    tests=planning()
    old.init(code,directory)
    sys.path.insert(0,str(Q))
    with patch.object(sys,'argv',['research',str(directory)]):
        import turns41 as turns, answers41 as answers, margin41 as margin, reader41 as reader
        import open41 as opening, delivery41 as delivery, visits41 as visits, cart41 as cart, wording41 as words, field41 as field
    store=old.store
    turns.store,turns.scope,turns.h=store,old.scope,old.scope.h
    original=store.trial
    store.trial=lambda a:raw if a==FINAL else original(a)
    assert store.trial(FINAL)==store.trial(old.FINAL)==code
    assert reader.driver is turns and delivery.driver is turns and margin.driver is turns

def panel(k):
    if k.startswith('basket/'):
        # The shopper simulator replaces the model adapter in sys.modules.
        # Start each cart replay in its original isolated interpreter.
        child=subprocess.run([sys.executable,'-IB',__file__,'--cart',k[7:]],input=raw.encode(),stdout=subprocess.PIPE,check=True)
        return json.loads(child.stdout.splitlines()[-1])
    if k=='turns':return turns.group(FINAL)
    if k=='parsed':return reader.group(FINAL)
    if k=='margin':return margin.group(FINAL)
    if k=='visits':
        def load(directory):
            assert directory==review
            return turns.scope,store
        take=store.trial
        with patch.object(visits,'setup',load),patch.object(store,'trial',lambda a:tests.BASE if a=='B' else take(a)):
            return [{k:str(v) for k,v in r.items()} for r in visits.replay(review) if r['arm']==FINAL]
    if k in ('responses','further','deliveries','phrases','archived'):
        m=store.load(FINAL)
        if k=='further':return {i:reader.run(m,case) for i,case in opening.designs() if i.startswith('further-')}
        if k=='deliveries':
            return [delivery.observe(FINAL,m,r['case']) for r in packed('delivery.json.xz') if r['arm']==FINAL]
        if k=='phrases':return [str(int(answers.send(m,t)['status']=='crowded')) for _,_,t in words.samples()]
        if k=='archived':
            @lru_cache(None)
            def classify(text):return answers.send(m,text)['status']
            return [classify(e['shopper_message'].strip()) for n in (57,58,59) for ep in field.prior.feed(n)
                    for e in ep['interaction'] if e.get('shopper_message')]
        with patch.object(sys,'argv',['legacy',str(review)]):answers.verify_legacy(m)
        out=[dict(arm=FINAL,reply=i,envelope=e,parser=p,context=c,**answers.send(m,answers.TEXTS[i],e,p,c))
             for i,e,p,c in answers.variants()]
        return [{k:str(v) for k,v in r.items()} for r in out]
    return old.panel(k)

def replay(name,directory,keys=None):
    code=source(name)
    assert code==approved()
    init(code,directory)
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
    assert source(name)==code
    return digests(out)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    if sys.argv[1]=='--cart':
        planning()
        sys.path.insert(0,str(Q))
        import cart41 as independent
        code=sys.stdin.buffer.read().decode()
        with patch.object(independent,'trial',lambda a:code):
            v=independent.run((FINAL,sys.argv[2]))
        print(json.dumps(dict(records=len(v),sha256=sha(json.dumps(v,sort_keys=True).encode()))))
        sys.exit(0)
    name=sys.argv[1]
    assert name in SOURCES[:2]
    data=replay(name,Path(sys.argv[2]),sys.argv[3:])
    if not sys.argv[3:]:
        assert data==digests(expected())
        write(('agent' if name=='agent.py' else 'dist')+'-panels.json',dict(sha256=SHA,source=name,groups=data))
