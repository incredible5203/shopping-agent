"""Re-run the selected build through the chronological and contact controls with unmodified buyers."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
from itertools import zip_longest
import runpy,sys,json,lzma,subprocess
J=Path(__file__).resolve().parent
A=J.parent/'v96-review'
I=runpy.run_path(str(J/'implement-Codex.py'))
import ast
def original(file,name,**env):
    p=A/(file+'-Codex.py')
    fn,=[v for v in ast.parse(p.read_text()).body if isinstance(v,ast.FunctionDef)and v.name==name]
    exec(compile(ast.Module([fn],type_ignores=[]),str(p),'exec'),env)
    return env[name]
G=runpy.run_path(str(A/'combined-Codex.py'))
H,D,pack,sha,read=[G[k]for k in ('H','D','pack','sha','read')]
def run(n):
    pair=H['load'](str(path))
    summary=Counter()
    changes={}
    for k,(m,c) in sorted(groups[n].items(),reverse=True):
        t=H['visit'](m,pair,c)
        original=expected[n][k]
        if t!=original:
            assert G['errors'](c,t)<=G['errors'](c,original),(n,k)
            assert all(i<=j for i,j in zip(G['timing'](c,t),G['timing'](c,original))),(n,k)
            assert original['contacts']==t['contacts']and original['effort']==t['effort']
            assert t['result']['writes']==original['result']['writes']and len(t['actions'])<=len(original['actions'])
            assert t['result']==original['result'] or (not t['result']['paid']and original['result']['paid']and not G['errors'](c,t)),(n,k)
            changes[k]=t
        errors=G['errors'](c,t)
        w,p=G['timing'](c,t)
        if 'allowed' not in c:
            w=len(t['result']['writes']) if not c['expected']['writes'] else 0
            p=int(bool(t['result']['paid'] and not c['expected']['paid']))
        summary.update(n=1, correct=int(not errors),valid=int(not errors and bool(t['result']['paid'])),
          charges=p,forbidden_ops=w,edit=int(bool(w)),unfinished=int(not t['result']['end']),
          steps=len(t['actions']),attempts=len(t['attempts']),requests=t['effort']['requests'])
    print(n,summary,flush=True)
    (q/(n+'-changes.xz')).write_bytes(lzma.compress(pack(changes),preset=1))
    print(n,'amended',len(changes),flush=True)
    return n,dict(inputs=sha(pack({k:c for k,(m,c) in groups[n].items()})),original=sha(pack(expected[n])),digest=sha(pack(expected[n]|changes)),stats=summary)
def schedule(job):
    deck=decks[job]
    pair=H['load'](str(path))
    obs={}
    for n,k,m,c in deck:
        t=H['visit'](m,pair,c)
        key=n+'/'+k
        if key in overrides:
            assert overrides[key]==t,(n,k)
            obs[key]=sha(pack(t))
            continue
        assert ref[key][0][2]==sha(pack(t)),key
        assert ref[key][1][2]==[sorted(G['errors'](c,t)),c['limit']-len(t['actions']),len(t['attempts'])]
        obs[key]=sha(pack(t))
    assert obs.keys()==ref.keys()
    return sha(pack(obs))
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'arms/pair97.py'
    assert sha(path.read_bytes())==I['PIN']
    groups=G['decks']()
    groups['protected'],protected=original('split','anchor',H=H,D=D,G=G)()
    split=D['unpack'](A/'split-Codex.json.xz')
    hist=D['unpack'](A/'histories-Codex.json.xz')
    expected={n:t['base96']|t['window']|split.get(n,{}).get('pair',{}) for n,t in hist.items()}
    expected['protected']=protected|split['protected']['pair']
    generator=original('order','samples',G=G,O=runpy.run_path(str(G['J']/'order-Codex.py')))
    ref=D['unpack'](A/'order-pair-Codex.json.xz')['observed']
    lists=generator()
    shuffled=[v for batch in zip_longest(*lists)for v in batch if v]
    decks=([v for g in lists for v in g],shuffled,shuffled[::-1])
    with get_context('fork').Pool(3) as pool:
        results=dict(pool.imap_unordered(run,sorted(groups,key=lambda n:-len(groups[n]))))
        (q/'authority-groups.json').write_bytes(pack(results))
    changed={n:D['unpack'](q/(n+'-changes.xz'))for n in groups}
    overrides={'trial-'+n+'/'+k:t for n,r in changed.items()for k,t in r.items()}
    for n,r in runpy.run_path(str(J/'scope-Codex.py'))['rows']().items():
        overrides.update({n+'/'+k:t for k,t in r.items()})
    raw=lzma.compress(pack(changed),preset=3)
    (q/'authority.json.xz').write_bytes(raw)
    with get_context('fork').Pool(3) as pool:
        schedules=pool.map(schedule,range(3))
    assert len(set(schedules))==1
    work=q/'probes'
    (work/'arms').mkdir(parents=True,exist_ok=True)
    for name,p in [('window',path),('base96',q/'arms/base96.py')]:
        (work/'arms'/(name+'.py')).write_bytes(p.read_bytes())
    subprocess.run([sys.executable,'-IB',str(G['J']/'challenge-Codex.py'),str(work),'--window'],check=True)
    assert (work/'challenge-joint.json.xz').read_bytes()==(G['J']/'challenge-joint-Codex.json.xz').read_bytes()
    report=dict(archive=sha(raw),program=I['PIN'],groups=results,schedules=schedules,per_schedule=len(ref),probe=read(work/'challenge-joint.json'))
    (q/'authority.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
