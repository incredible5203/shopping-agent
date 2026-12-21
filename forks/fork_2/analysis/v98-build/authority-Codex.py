"""Check actual dialogue effects, including timing, on the full fixed histories and three mixed schedules."""
from pathlib import Path
from collections import Counter
from itertools import zip_longest
from multiprocessing import get_context
import runpy,json,lzma,sys,subprocess
J=Path(__file__).resolve().parent
B=J.parent/'v97-build'
P=J.parent/'v98-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
V=runpy.run_path(str(B/'authority-Codex.py'))
X=runpy.run_path(str(P/'experiment-Codex.py'))
G,H,D,sha,read,pack,A,original=[V[k]for k in ('G','H','D','sha','read','pack','A','original')]
def run(n):
    pair=H['load'](str(path))
    summary=Counter()
    obs={}
    for k,(m,c)in sorted(groups[n].items(),reverse=True):
        t=obs[k]=H['visit'](m,pair,c)
        assert t==expected[n][k],(n,k)
        summary.update(X['evaluate'](c,before[n][k],t))
    ref=read(P/'interactions-Codex.json')['stats']['joint'][n] if n=='protected'else read(P/'complete-Codex.json')['results']['joint']['stats'][n]
    assert summary==ref
    print(n,summary['n'],summary['correct'],flush=True)
    return n,dict(stats=summary,digest=sha(pack(obs)),baseline=sha(pack(before[n])),inputs=sha(pack({k:c for k,(m,c)in groups[n].items()})))
def schedule(i):
    return V['schedule'](i)
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'arms/wait98.py'
    assert sha(path.read_bytes())==I['PIN']
    groups=G['decks']()
    groups['protected'],_=original('split','anchor',H=H,D=D,G=G)()
    before=X['history']()
    before['protected']=D['unpack'](P/'interactions-Codex.json.xz')['observed']['base97']['protected']
    delta=D['unpack'](P/'complete-Codex.json.xz')['joint']
    expected={n:rows|delta.get(n,{})for n,rows in before.items()}
    prior=read(B/'authority-Codex.json')
    assert set(before)==set(groups)
    with get_context('fork').Pool(3) as pool:
        results=dict(pool.imap_unordered(run,sorted(groups,key=lambda n:-len(groups[n]))))
    for n,r in results.items():
        assert r['inputs']==prior['groups'][n]['inputs']
        assert r['baseline']==prior['groups'][n]['digest']
    gen=original('order','samples',G=G,O=runpy.run_path(str(G['J']/'order-Codex.py')))
    ref=D['unpack'](A/'order-pair-Codex.json.xz')['observed']
    lists=gen()
    mixed=[v for batch in zip_longest(*lists)for v in batch if v]
    decks=([v for g in lists for v in g],mixed,mixed[::-1])
    overrides={'trial-'+n+'/'+k:t for n,rows in expected.items() for k,t in rows.items()}
    for n,rows in runpy.run_path(str(B/'scope-Codex.py'))['rows']().items():
        overrides.update({n+'/'+k:t for k,t in rows.items()})
    V['schedule'].__globals__.update(path=path,ref=ref,decks=decks,overrides=overrides)
    with get_context('fork').Pool(3) as pool:schedules=pool.map(schedule,range(3))
    assert len(set(schedules))==1 and len(ref)==1038
    work=q/'probes'
    (work/'arms').mkdir(parents=True,exist_ok=True)
    for name,p in [('window',path),('base96',q/'arms/base96.py')]:
        (work/'arms'/(name+'.py')).write_bytes(p.read_bytes())
    subprocess.run([sys.executable,'-IB',str(G['J']/'challenge-Codex.py'),str(work),'--window'],check=True)
    assert (work/'challenge-joint.json.xz').read_bytes()==(G['J']/'challenge-joint-Codex.json.xz').read_bytes()
    report=dict(program=I['PIN'],groups=results,schedules=schedules,per_schedule=len(ref),probe=read(work/'challenge-joint.json'))
    assert report['probe']==prior['probe']
    (q/'authority.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
