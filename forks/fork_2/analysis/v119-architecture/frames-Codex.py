"""Resolve changes against the exact v118 history. Re-execute every changed revision profile."""
from pathlib import Path
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
E=runpy.run_path(str(K.parent/'v119-plan/conditions-Codex.py'))
R=runpy.run_path(str(K.parent/'v119-plan/revisions-Codex.py'))['R']
B=K.parent/'v118-build'
def main(q,out):
    summary={};data={}
    def compare(name,key,a,b,state='frames'):
        assert dict(a,**{state:b[state]})==b and len(a[state])==len(b[state]),(name,key)
        changes=[]
        for i,(x,y)in enumerate(zip(a[state],b[state])):
            if x==y:continue
            for field in sorted(x.keys()|y.keys()):
                if x.get(field)!=y.get(field):
                    changes.append([i,field,x.get(field),y.get(field)])
                    summary.setdefault(name,Counter())[str(changes[-1][1:])]+=1
        assert changes
        data.setdefault(name,{})[key]=changes
    assert not E['raw'](B/'screen-selected-Codex.json.xz')
    for n,group in E['raw'](q/'screen-selected-Codex.json.xz').items():
        for k,(_,a,b) in group.items():compare('stores',n+'/'+k,a,b)
    assert not any(E['raw'](B/'full-selected-Codex.json.xz').values())
    old=E['raw'](B/'dialogue-Codex.json.xz')
    for nk,b in E['raw'](out/'dialogue-Codex.json.xz').items():
        n,k=nk.split('/',1)
        compare('dialogue',nk,old['delta']['selected'][n].get(k,old['base'][n][k]),b)
    old=E['raw'](B/'combined-Codex.json.xz')
    new=E['raw'](out/'local_explicit_pause-revisions-Codex.json.xz')
    pairs={arm:R['api']('office')['FIX']['load'](str(q/f'arms/{arm}.py'))for arm in ('base','selected')}
    original=R['U']['groups']()
    assert original==old['inputs']
    reordered={}
    for n,group in new.items():
        for k,b in group.items():
            c=original[n][k]
            a=old['delta']['selected'][n].get(k,old['base'][n][k])
            rows=[]
            for arm,expected in [('base',a),('selected',b)]:
                obs=json.loads(R['pack'](R['api'](n)['visit'](pairs[arm],c)))
                assert R['profile'](n,c,obs)==expected
                replay=json.loads(R['pack'](R['api'](n)['visit'](pairs[arm],old['inputs'][n][k])))
                if replay!=obs:
                    assert dict(obs,attempts=replay['attempts'])==replay
                    reordered[arm+'/'+n+'/'+k]=[obs['attempts'],replay['attempts']]
                rows.append(obs)
            compare('revisions',n+'/'+k,*rows,'states')
    old=runpy.run_path(str(K.parent/'v111-plan/full-Codex.py'))['setup']()[1]
    for n,group in E['raw'](q/'full-selected-Codex.json.xz').items():
        for k,b in group.items():compare('protected'if n=='protected'else'chronological',n+'/'+k,old[n][k],b)
    counts={n:len(r)for n,r in data.items()}
    print(counts,summary)
    E['save'](out,'frames',dict(events=data,reordered=reordered),dict(counts=counts,fields=summary,reordered=len(reordered)))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
