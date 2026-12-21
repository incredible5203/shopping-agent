"""Cross each price test with the edit change. Require full observed row equality."""
from pathlib import Path
from multiprocessing import get_context
import json,runpy,sys
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J/'amount-check-Codex.py'))
G,sha,pack=A['G'],A['sha'],A['pack']
def run(job):G['run'](job)
def programs():
    result={'joint89':T['build']('joint89'),'carry89':T['A']['retained'](T['build']('factual'))}
    for a,v in zip(result,('patch','retained')):
        assert result[a]==T['R']['trial'](T['A'][v](T['base']),'factual')
    return result
def report(q):
    data={}
    for n in A['names']:
        d=A['unpack'](J/f'amount-{n}-Codex.json.xz')
        old,p=A['earlier'](n,d['specs'])
        assert p==d['previous']
        patch=old.get('base',{})|d['base']|old.get('patch',{})|d['patch']
        pair=data[n]={}
        for a,b in [('joint89',patch),('carry89',patch|d['retained'])]:
            if q!=J:
                r=json.loads((q/f'{n}-{a}.json').read_bytes())
                assert b.keys()==r.keys()and b==r,(n,a,[k for k in r if r[k]!=b[k]][:3])
            pair[a]=dict(records=len(b),correct=sum(not x['errors']for x in b.values()),sha256=sha(pack(b)))
    result=dict(panels=data,programs={a:T['meta'](s)for a,s in programs().items()})
    f=q/'cross-Codex.json'
    if q==J:assert json.loads(f.read_bytes())==result
    else:f.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        (q/'arms').mkdir(parents=True,exist_ok=True)
        for k,s in programs().items():(q/f'arms/{k}.py').write_text(s)
        with get_context('fork').Pool(3)as pool:pool.map(run,[(q,n,a)for n in A['names']for a in programs()],chunksize=1)
    report(q)
