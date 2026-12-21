"""Preserve the five older failure lists along with every current observation by digest."""
from pathlib import Path
from hashlib import sha256
import json,re,runpy,sys
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def normalize(p,a):
    h=T['meta'](T['build'](a))['sha256']
    data=json.loads(p.read_bytes())
    assert data['source']==h
    rows=data['checks']
    assert len(rows)==54
    for r in rows:
        if r['name'] in ('v23_holdout_'+h[:10],'v22_combined_'+h[:10]):
            assert r['name'].endswith(h[:10])
            r['name']=r['name'][:-10]+'<source>'
        if r['name']=='v22_basket':
            r['last_line'],n=re.subn(r'"seconds": [0-9.e+-]+','"seconds": <elapsed>',r['last_line'])
            assert n==1
    assert sum(r['name'].endswith('<source>')for r in rows)==2
    return rows
def audit(q,p):
    x=normalize(q/'gates-attributed/rev-checks.json','current')
    y=normalize(p/'gates-verified/rev-checks.json','verified')
    assert x==y and sum(not r['historical']and not r['exit']for r in y)==49
    result=[dict(name=r['name'],exit=r['exit'],historical=r['historical'],sha256=digest(r),
                 issues=len(r['reported']))for r in x]
    return dict(observations=result,sha256=digest(x))
if __name__=='__main__':print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=1,sort_keys=True))
