"""Re-run the selected buyer and seller contracts against the two pinned sources."""
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
import json,lzma,sys,time,runpy,subprocess
J=Path(__file__).resolve().parent
P=J.parent/'v109-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
X=runpy.run_path(str(P/'dialogue-Codex.py'))
H,D,sha,read,pack=[X[k]for k in ('H','D','sha','read','pack')]
def expected():
    t=read(P/'decision-Codex.json')
    return dict(program=I['META'],archives={n:read(P/(n+'-Codex.json'))['archive'] for n in ('scale','scaled','scale-actors','scale-scope','wide','full-scale','screen-scale')},
        sellers=read(P/'sellers-scale-Codex.json'),prior=read(P/'retained-scale-Codex.json')['results'],
        observed=t['dialogues'],prices=t['prices'],quantity=t['numeric'])
def execute(job):
    arm,order=job
    data={}
    ms=[]
    pair=H['load'](str(root/f'arms/{arm}.py'))
    for n,k in orders[order]:
        m,c=groups[n][k]
        start=time.process_time_ns()
        t=H['visit'](m,pair,c)
        ms.append((time.process_time_ns()-start)/1000000)
        ref=d['delta'][arm][n].get(k,d['base'][n][k])
        assert t==ref,(n,k,arm,order)
        data[n+'/'+k]=t
    assert len(data)==8597
    print(arm,order,len(data),flush=True)
    return arm+'/'+str(order),dict(observed=sha(pack(data)),visits=len(ms),cpu=sum(ms)/1000,median_ms=sorted(ms)[len(ms)//2],p95_ms=sorted(ms)[int(.95*len(ms))])
def run(q):
    global root,orders,groups,d
    root=q/'contracts'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    meta=dict(scale=I['META'],base108=I['I']['META'])
    for arm,source in [('scale',q/'arms/scale109.py'),('base108',I['F']/'agent_v108.py')]:
        raw=source.read_bytes()
        assert sha(raw)==meta[arm]['sha256']
        (root/f'arms/{arm}.py').write_bytes(raw)
    (root/'meta.json').write_bytes(pack(meta))
    for n,h in expected()['archives'].items():assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    groups,_=X['get']('scale')
    d=D['unpack'](P/'scale-Codex.json.xz')
    assert d['inputs']=={n:{k:c for k,(m,c)in g.items()}for n,g in groups.items()}
    blocks=[[(n,k)for k in sorted(g,reverse=True)]for n,g in reversed(list(groups.items()))]
    mixed=[x for r in zip_longest(*blocks)for x in r if x]
    orders=([x for r in blocks for x in r],mixed,mixed[::-1])
    jobs=[(a,i)for a in meta for i in range(3)]
    with get_context('fork').Pool(4)as pool:times=dict(pool.imap_unordered(execute,jobs))
    for a in meta:assert len({times[f'{a}/{i}']['observed'] for i in range(3)})==1
    (q/'effort.json').write_bytes(pack(times))
    last(q)
def last(q):
    root=q/'contracts'
    assert sha((root/'arms/scale.py').read_bytes())==I['PIN']
    meta=read(root/'meta.json')
    sys.argv[1]='scaled'
    price=runpy.run_path(str(P/'price-Codex.py'))
    price['trial'].__globals__.update(root=root,meta=meta)
    cases=D['unpack'](P/'scaled-Codex.json.xz')
    for arm in meta:
        observed=price['trial'](arm)[1]
        assert len(observed)==844 and observed==cases['base']|cases['delta'][arm]
    for name in ('scale-actors','scale-scope'):
        sys.argv[1]=name
        context=runpy.run_path(str(P/'context-Codex.py'))
        assert context['study'](root,list(meta))==D['unpack'](P/(name+'-Codex.json.xz'))
    numeric=runpy.run_path(str(P/'expanded-Codex.py'))
    env=numeric['run'].__globals__
    env.update(wide=True,q=root,meta=meta)
    env['deck']=numeric['cases']()
    ref=D['unpack'](P/'wide-Codex.json.xz')
    assert json.loads(pack(env['deck']))==ref['inputs']
    for arm in meta:
        assert json.loads(pack(numeric['run'](arm)[1]))==ref['rows'][arm]
    for study in ('retained','sellers'):
        subprocess.run([sys.executable,'-IB',str(P/'retention-Codex.py'),str(root),study,'--scale'],check=True)
    (root/'verified.json').write_bytes(pack(expected()))
if __name__=='__main__':(last if '--resume'in sys.argv else run)(Path(sys.argv[1]))
