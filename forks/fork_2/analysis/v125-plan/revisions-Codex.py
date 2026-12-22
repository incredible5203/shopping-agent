"""Expand sparse revisions, including the state hidden behind each summary digest."""
from pathlib import Path
import runpy,sys,json,lzma
from collections import Counter
K=Path(__file__).resolve().parent
A=K.parent
E=runpy.run_path(str(A/'v119-plan/conditions-Codex.py'))
R=runpy.run_path(str(A/'v111-plan/revisions-Codex.py'))
def main(q,out):
    inputs=R['U']['groups']()
    old=R['load'](A/'v119-build/combined-Codex.json.xz')
    assert old['inputs']==inputs
    meta=json.loads((q/'meta.json').read_bytes())
    obs={};cases={};counts=Counter();changes={}
    for arm in ('base','combined'):
        path=q/f'arms/{arm}.py'
        assert E['sha'](path.read_bytes())==meta[arm]['sha256']
        pair=R['api']('office')['FIX']['load'](str(path))
        changed=cases[arm]={}
        for n,k in R['order'](inputs,1):
            c=inputs[n][k]
            value=json.loads(R['pack'](R['api'](n)['visit'](pair,c)))
            profile=R['profile'](n,c,value)
            ref=old['delta']['selected'][n].get(k,old['base'][n][k])
            if profile!=ref:changed.setdefault(n,{})[k]=profile
            if arm=='base':
                obs[n,k]=value
                counts['n']+=1
                continue
            prior=obs[n,k]
            if value!=prior:
                counts['visits']+=1
                states=prior.pop('states')
                observed=value.pop('states')
                assert value==prior,(n,k)
                deltas=changes[n+'/'+k]=[]
                for i,(before,after)in enumerate(zip(states,observed,strict=True)):
                    assert before.keys()==after.keys()
                    for key,v in before.items():
                        w=after[key]
                        if v==w:continue
                        deltas.append([i,key,v,w,states[0]['ceiling']])
                        counts[key]+=1
    cases['changes']=changes
    print(counts,flush=True)
    E['save'](out,'revision-state',cases,dict(counts=counts,programs={arm:meta[arm]for arm in ('base','combined')}))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
