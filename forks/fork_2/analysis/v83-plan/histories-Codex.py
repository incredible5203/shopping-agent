"""Reconstruct all earlier dialogue histories and require an explanation of every change."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,lzma
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v82-plan/verify-Codex.py'))
G=runpy.run_path(str(A/'v73-plan/inventory-Codex.py'))
read=V['read']
def check(q=None):
    if q is None:
        data=V['unpack'](J/'histories-Codex.json.xz')
    else:
        data=read(q/'retained-mqwax/histories.json')
        (q/'histories-Codex.json.xz').write_bytes(V['pack'](data))
    frozen=read(A/'v73-plan/histories-Codex.json')
    original=G['dialogs']()
    assert len(data)==28 and data.keys()==frozen.keys()==original.keys()
    held=[]
    saved=[]
    baseline={}
    results={}
    cases=before=after=0
    for name,raw in original.items():
        p=frozen[name]['bpqcsr']
        cand=data[name]['mqwax']
        assert set(data[name])=={'mqwax'}
        r=raw|p['changes']
        t=raw|cand['changes']
        assert G['M']['compare'](raw,r)==p and G['M']['compare'](raw,t)==cand
        baseline[name]=dict(bpqcsr=p)
        results[name]=dict(bpqcsr=cand)
        assert not V['no_harm'](name,r,t)
        cases+=len(r)
        before+=p['correct']
        after+=cand['correct']
        for k,x in r.items():
            y=t[k]
            if x==y:continue
            if x['public']!=y['public']:
                assert x['states']==y['states'] and x['errors']==['unauthorized payment'] and not y['errors']
                assert k.split('/')[0] in ('first','personal')
                held.append(name+'/'+k)
                continue
            assert not x['errors']and x['public']['paid']>0
            assert k.split('/')[0]in ('now','ownthenyes')
            states=[s[:]for s in x['states']]
            cap=states[0][3]
            assert cap[0]==x['public']['paid'] and cap[1]is False
            for state in states:
                if state[1]==2:
                    assert state[3]is None
                    state[3]=cap
            assert dict(x,states=states)==y
            saved.append(name+'/'+k)
    assert (cases,before,after,len(held),len(saved))==(6156,5856,5880,24,32)
    digest=V['digest']
    assert digest(baseline)==V['read'](A/'v82-build/validation-Codex.json')['retained']['normalized_results']['histories']
    result=dict(cases=cases,before=before,after=after,prevented=sorted(held),reinstated=sorted(saved),
                normalized=digest(results),original=digest(baseline))
    if q is None:assert result==read(J/'histories-Codex.json')
    return result
if __name__=='__main__':
    if sys.argv[1]=='--archive':
        check()
        print('Reconstructed 6,156 histories, 24 prevented charges and 32 restored price conditions.')
    else:print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
