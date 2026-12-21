"""Rescore overlapping records against v96 and audit distinct changes in contact and external effects."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
A=J.parent
V=A/'v94-dependencies'
P=A/'v90-plan'
T=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(P/'other-Codex.py'))
W=runpy.run_path(str(P/'change-wait-Codex.py'))
pack,sha=R['pack'],R['sha']
read=T['read']
def rows(p):
    data=p.with_suffix('.json.xz').read_bytes()
    assert sha(data)==read(p)['archive']
    return json.loads(lzma.decompress(data))
def run(q,old):
    other=rows(P/'other-Codex.json')
    change=rows(P/'change-wait-Codex.json')
    prev=R['unpack'](A/'v93-plan/survival-Codex.json.xz')
    results={}
    for group in ('survival','cross'):
        name=group+'-Codex.json'
        before=rows(V/name)
        after=rows(q/group/name)
        ref,trial=[read(f)['panels']for f in (V/name,q/group/name)]
        assert after.keys()==before.keys()==ref.keys()==trial.keys()
        changed={n for n in before if before[n]!=after[n]}
        assert changed==({'cart','closure','stress'}if group=='survival'else {'interrupted','novel','words'})
        for n in sorted(changed):
            if n=='cart':
                assert trial[n]['current']==read(J/'scope-Codex.json')['panels']['tape']['after']
                continue
            if group=='cross':
                base=read(old/group/(n+'-terms96.json'))
                assert sha(pack(base))==ref[n]['sha256']
                check=lambda k,r:r['errors']
                digest='sha256'
            else:
                if n=='closure':
                    cases,prior,h=R['panel'](n)
                    base=prior|other[n]
                    check=lambda k,r:h['errors'](cases[k],r)
                else:
                    _,prior=W['baselines'](P)
                    base=prior[n]|change[n]
                    check=lambda k,r:[]
                base|=prev[n]|before[n]
                digest='current'
                assert sha(pack(base))==ref[n][digest]
            assert not before[n] and sha(pack(base|after[n]))==trial[n][digest],n
            if n=='closure':
                path=J/'expiry-Codex.json.xz'
                bad=R['unpack'](path)['closure']
                lost=Counter(k.split('/')[0] for k,r in bad.items() if not check(k,base[k]) and check(k,r))
                assert sum(lost.values())==80
                assert all(k not in after[n]or not check(k,after[n][k])for k,r in bad.items() if not check(k,base[k])and check(k,r))
                results['rejected']=dict(program=T['EXPIRY'],archive=sha(path.read_bytes()),lost=lost)
            totals=Counter()
            for k,t in after[n].items():
                b=base[k]
                x,y=set(check(k,b)),set(check(k,t))
                assert y<=x,(k,x,y)
                if n=='stress':assert dict(t,frames=b['frames'])==b
                for f in ('contacts','local','local_inference','questions','messages'):
                    if f in t:assert t[f]==b[f],(k,f)
                f='resources'if 'resources'in t else'effort'
                assert all(v<=b[f][a]for a,v in t[f].items()if a not in ('declined',)),(n,k,b[f],t[f])
                key='actual' if 'actual'in t else 'result'
                assert not t[key].get('paid') or t[key].get('paid')==b[key].get('paid'),k
                if x==y:assert t[key]==b[key],(k,x,y)
                totals.update(changes=1,gains=int(bool(x)and not y),removed=int(bool(b[key].get('paid')and not t[key].get('paid'))))
            results[n]=totals
            print(n,totals,flush=True)
    (q/'transfer.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
