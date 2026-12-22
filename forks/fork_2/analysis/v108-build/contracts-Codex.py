"""Re-run the selected buyer and seller contracts against the two pinned sources."""
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
import json,lzma,sys,time,runpy,subprocess
J=Path(__file__).resolve().parent
P=J.parent/'v108-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
X=runpy.run_path(str(P/'dialogue-Codex.py'))
H,D,sha,read,pack=[X[k]for k in ('H','D','sha','read','pack')]
def expected():
    t=read(P/'decision-Codex.json')
    return dict(program=I['META'],archives={n:read(P/(n+'-Codex.json'))['archive'] for n in ('closing-words','closing','close','full-close','screen-close')},
        sellers=read(P/'sellers-close-Codex.json'),prior=read(P/'retained-close-Codex.json')['results'],
        observed=t['dialogues'],prices=t['price'])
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
    assert len(data)==7541
    print(arm,order,len(data),flush=True)
    return arm+'/'+str(order),dict(observed=sha(pack(data)),visits=len(ms),cpu=sum(ms)/1000,median_ms=sorted(ms)[len(ms)//2],p95_ms=sorted(ms)[int(.95*len(ms))])
def run(q):
    global root,orders,groups,d
    root=q/'contracts'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    meta=dict(close=I['META'],base107=I['I']['META'])
    for arm,source in [('close',q/'arms/close108.py'),('base107',I['F']/'agent_v107.py')]:
        raw=source.read_bytes()
        assert sha(raw)==meta[arm]['sha256']
        (root/f'arms/{arm}.py').write_bytes(raw)
    (root/'meta.json').write_bytes(pack(meta))
    for n,h in expected()['archives'].items():assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    groups,_=X['get']('closing-words')
    d=D['unpack'](P/'closing-words-Codex.json.xz')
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
    assert sha((root/'arms/close.py').read_bytes())==I['PIN']
    cases=D['unpack'](P/'closing-Codex.json.xz')
    hold=D['unpack'](P/'close-Codex.json.xz')
    for arm in ('close','base107'):
        price=runpy.run_path(str(P/'price-Codex.py'))
        p=root/f'arms/{arm}.py'
        O=price['O']
        for n,r in [('original',O['run'](p)),('extra',price['fresh'](O['F']['load'](str(p))))]:
            assert r==cases['base'][n]|cases['delta'][arm][n]
        pair=O['F']['load'](str(p))
        answers=O['play'].__globals__['ANSWERS']
        rows=hold['results'][arm]
        for k,r in sorted(rows.items(),reverse=True):
            tag,n,delta=k.split('/')
            answers[tag]=r['answer'],rows[tag+'/'+n+'/0']['valid']
            assert O['play'](pair,int(n),'pay',int(delta),117,tag)==r
    for study in ('retained','sellers'):
        subprocess.run([sys.executable,'-IB',str(P/'retention-Codex.py'),str(root),study,'--close'],check=True)
    (root/'verified.json').write_bytes(pack(expected()))
if __name__=='__main__':(last if '--resume'in sys.argv else run)(Path(sys.argv[1]))
