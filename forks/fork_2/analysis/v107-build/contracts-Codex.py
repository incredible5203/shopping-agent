"""Re-run the selected branch against immutable observations and original buyer instructions."""
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
from collections import Counter
import json,lzma,sys,time,runpy,subprocess
J=Path(__file__).resolve().parent
P=J.parent/'v107-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
X=runpy.run_path(str(P/'experiment-Codex.py'))
H,D,G,sha,read,pack=[X[k]for k in ('H','D','G','sha','read','pack')]
def expected():
    return dict(program=I['META'],archives={n:read(P/(n+'-Codex.json'))['archive'] for n in ('sequence','negative','chain-wording','full-chain','screen-chain','retained','chain-products')},
        sellers=read(P/'chain-sellers-Codex.json'),prior=read(P/'retained-Codex.json')['results'],
        observed={n:read(P/(n+'-Codex.json'))['stats']['chain']['all'] for n in ('sequence','negative','chain-wording')})
def execute(job):
    n,arm,order=job
    cases,rows,delta=decks[n]
    data={}
    ms=[]
    pair=H['load'](str(root/f'arms/{arm}.py'))
    groups=[sorted(g.items())for g in cases.values()]
    mix=[x for r in zip_longest(*groups)for x in r if x]
    source=([x for r in groups for x in r],mix,mix[::-1])[order]
    for k,(m,c)in source:
        start=time.process_time_ns()
        t=H['visit'](m,pair,c)
        ms.append((time.process_time_ns()-start)/1000000)
        ref=delta.get(k,rows[k])if arm=='chain'else rows[k]
        assert ref==t,(n,arm,order,k,[x for x in t if t[x]!=ref[x]])
        data[k]=t
    assert data.keys()==rows.keys()
    print(n,arm,order,len(data),flush=True)
    return '/'.join(map(str,job)),dict(observed=sha(pack(data)),visits=len(ms),cpu=sum(ms)/1000,median_ms=sorted(ms)[len(ms)//2],p95_ms=sorted(ms)[int(.95*len(ms))])
def run(q):
    global root,decks
    root=q/'contracts'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    meta=dict(chain=I['META'],base106=I['I']['META'])
    for arm,source in [('chain',q/'arms/chain107.py'),('base106',I['F']/'agent_v106.py')]:
        raw=source.read_bytes()
        assert sha(raw)==meta[arm]['sha256']
        (root/f'arms/{arm}.py').write_bytes(raw)
    (root/'meta.json').write_bytes(pack(meta))
    doc=expected()
    for n,h in doc['archives'].items():assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    decks={}
    m,cs=runpy.run_path(str(P/'wording-Codex.py'))['cases']()
    neg=runpy.run_path(str(P/'negative-Codex.py'))['cases']()
    for name,method,deck in [('negative',G['R']['visit'],neg),('chain-wording',m,cs)]:
        raw=D['unpack'](P/(name+'-Codex.json.xz'))
        assert raw['inputs']==deck
        groups={}
        for k,c in deck.items():groups.setdefault(k.split('/')[0],{})[k]=(method,c)
        decks[name]=(groups,raw['base'],raw['changes']if name=='chain-wording'else raw['delta']['chain'])
    d=D['unpack'](P/'sequence-Codex.json.xz')
    groups=X['decks'](True)
    assert d['inputs']=={n:{k:c for k,(m,c)in g.items()}for n,g in groups.items()}
    def flatten(group):return {n+'/'+k:t for n,rows in group.items()for k,t in rows.items()}
    decks['sequence']=({n:{n+'/'+k:t for k,t in g.items()}for n,g in groups.items()},flatten(d['base']),flatten(d['delta']['chain']))
    jobs=[(n,'chain',i)for n in decks for i in range(3)]+[(n,'base106',0)for n in decks]
    with get_context('fork').Pool(4)as pool:times=dict(pool.imap_unordered(execute,jobs))
    for n in decks:assert len({times[f'{n}/chain/{i}']['observed'] for i in range(3)})==1
    (q/'effort.json').write_bytes(pack(times))
    last(q)
def last(q):
    import importlib.util
    root=q/'contracts'
    assert sha((root/'arms/chain.py').read_bytes())==I['PIN']
    doc=expected()
    spec=importlib.util.spec_from_file_location('retained107',P/'retained-Codex.py')
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    r=vars(module)
    assert r['report'](r['collect'](root))==read(P/'retained-Codex.json')
    subprocess.run([sys.executable,'-IB',str(P/'alternative-Codex.py'),'sellers',str(root)],check=True)
    (root/'verified.json').write_bytes(pack(doc))
if __name__=='__main__':(last if '--resume'in sys.argv else run)(Path(sys.argv[1]))
