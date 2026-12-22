"""Recompute timed authority and all mixed visits against the approved raw outputs."""
from pathlib import Path
from collections import Counter
from itertools import zip_longest
from multiprocessing import get_context
import runpy,json,lzma,sys,subprocess
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v105-build'
P=A/'v106-plan/recheck'
I=runpy.run_path(str(J/'implement-Codex.py'))
U=runpy.run_path(str(P.parent/'full-Codex.py'))
G,H,D,sha,read,pack=[U[k]for k in ('G','H','D','sha','read','pack')]
V=U['V']['V']
def run(n):
    pair=H['load'](str(path))
    obs={}
    for k,(m,c)in sorted(groups[n].items()):
        t=obs[k]=H['visit'](m,pair,c)
        assert t==expected[n][k],(n,k)
    print(n,len(obs),flush=True)
    return n,dict(digest=sha(pack(obs)),baseline=sha(pack(before[n])),inputs=sha(pack({k:c for k,(m,c)in groups[n].items()})))
def schedule(i):return V['schedule'](i)
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'arms/basket106.py'
    assert sha(path.read_bytes())==I['PIN']
    groups,before=U['setup']()
    delta=D['unpack'](P/'full-scoped-Codex.json.xz')
    expected={n:rows|delta[n]for n,rows in before.items()}
    prior=read(B/'authority-Codex.json')
    with get_context('fork').Pool(3) as pool:
        results=dict(pool.imap_unordered(run,sorted(groups,key=lambda n:-len(groups[n]))))
    stats=U['summarize'](groups,before,delta)
    assert stats==read(P/'full-scoped-Codex.json')['stats']
    for n,r in results.items():
        assert r['inputs']==prior['groups'][n]['inputs']and r['baseline']==prior['groups'][n]['digest']
        r['stats']=stats[n]
    gen=V['original']('order','samples',G=G,O=runpy.run_path(str(G['J']/'order-Codex.py')))
    ref=D['unpack'](A/'v96-review/order-pair-Codex.json.xz')['observed']
    lists=gen()
    mixed=[v for batch in zip_longest(*lists)for v in batch if v]
    decks=([v for g in lists for v in g],mixed,mixed[::-1])
    overrides={'trial-'+n+'/'+k:t for n,rows in expected.items() for k,t in rows.items()}
    for n,rows in runpy.run_path(str(A/'v97-build/scope-Codex.py'))['rows']().items():
        overrides.update({n+'/'+k:t for k,t in rows.items()})
    for n,rows in D['unpack'](A/'v99-plan/screen-carry-Codex.json.xz').items():
        overrides.update({n+'/'+k:t for k,(c,b,t) in rows.items()})
    for n,rows in D['unpack'](A/'v100-plan/screen-reply-Codex.json.xz').items():
        if n!='paper':overrides.update({n+'/'+k:t for k,(c,b,t) in rows.items()})
    for n,rows in D['unpack'](A/'v101-plan/screen-combined-Codex.json.xz').items():
        overrides.update({n+'/'+k:t for k,(c,b,t) in rows.items()})
    for n,rows in D['unpack'](A/'v102-plan/screen-combined-Codex.json.xz').items():
        overrides.update({n+'/'+k:t for k,(c,b,t) in rows.items()})
    for n,rows in D['unpack'](A/'v103-plan/screen-scoped-Codex.json.xz').items():
        overrides.update({n+'/'+k:t for k,(c,b,t) in rows.items()})
    for n,rows in D['unpack'](A/'v104-plan/screen-renew-Codex.json.xz').items():
        overrides.update({n+'/'+k:t for k,(c,b,t) in rows.items()})
    assert not any(D['unpack'](P/'screen-scoped-Codex.json.xz').values())
    V['schedule'].__globals__.update(path=path,ref=ref,decks=decks,overrides=overrides)
    with get_context('fork').Pool(3) as pool:schedules=pool.map(schedule,range(3))
    assert len(set(schedules))==1 and len(ref)==1038
    print('Schedules',schedules,flush=True)
    work=q/'probes'
    (work/'arms').mkdir(parents=True,exist_ok=True)
    for name,p in [('window',path),('base96',q/'arms/base96.py')]:
        (work/'arms'/(name+'.py')).write_bytes(p.read_bytes())
    subprocess.run([sys.executable,'-IB',str(G['J']/'challenge-Codex.py'),str(work),'--window'],check=True)
    assert (work/'challenge-joint.json.xz').read_bytes()==(G['J']/'challenge-joint-Codex.json.xz').read_bytes()
    report=dict(program=I['PIN'],groups=results,schedules=schedules,per_schedule=len(ref),probe=read(work/'challenge-joint.json'))
    assert report['probe']==prior['probe']
    (q/'authority.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
