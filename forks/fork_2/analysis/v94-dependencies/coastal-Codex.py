"""Reapply the integrated decision to the field-recording shop with state and effect comparison."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
B=J.parent/'v89-build'
M=runpy.run_path(str(B/'tidelog-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
sha,pack=M['sha'],M['pack']
arm='linked94'
def run(job):return M['execute'](job)
def score(q):
    doc=json.loads(lzma.decompress((B/'tidelog-Codex.json.xz').read_bytes()))
    b=doc['rows']['v89']|json.loads(lzma.decompress((J.parent/'v90-plan/coastal-Codex.json.xz').read_bytes()))
    b|=json.loads(lzma.decompress((J.parent/'v93-plan/coastal-Codex.json.xz').read_bytes()))
    cs=doc['cases']
    assert len(b)==2160 and cs==json.loads(pack(M['contracts']()))
    f=q/'coastal-Codex.json.xz'
    if q!=J:
        raw=(q/f'{arm}-alternating.json').read_bytes()
        assert raw==(q/f'{arm}-reversed.json').read_bytes()==(q/f'{arm}-reloaded.json').read_bytes()
        rows=json.loads(raw)
        assert rows.keys()==b.keys()
        f.write_bytes(lzma.compress(pack({k:r for k,r in rows.items()if r!=b[k]}),preset=4))
    rows=b|json.loads(lzma.decompress(f.read_bytes()))
    groups={}
    for k,c in cs.items():
        a,r=b[k],rows[k]
        x,y=[M['issues'](c,z)for z in (a,r)]
        assert set(y)<=set(x)and a['contacts']==r['contacts']and a['local']==r['local'],k
        assert all(v<=a['effort'][f]for f,v in r['effort'].items()),k
        assert all(v==a['result'][f]or v==c['expected'][f]for f,v in r['result'].items()),k
        assert r['actions']==a['actions']or x and not y,k
        for group in ('all',*k.split('/')):
            groups.setdefault(group,Counter()).update(total=1,correct=int(not y),gains=int(bool(x)and not y),changed=int(r!=a),
                  actions=int(a['actions']!=r['actions']),charges=int('prohibited charge'in y),edits=int('forbidden edit'in y),
                  retry=int('retry'in y),missed=int('missed order'in y))
    result=dict(program=T['meta'](T['build'](arm)),archive=sha(f.read_bytes()),baseline=sha(pack(b)),records=sha(pack(rows)),groups=groups)
    dest=q/'coastal-Codex.json'
    if q==J:assert json.loads(pack(result))==json.loads(dest.read_bytes())
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(groups['all'])
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        path=q/f'arms/{arm}.py'
        assert path.read_text()==T['build'](arm)
        with get_context('fork').Pool(2)as pool:h=pool.map(run,[(path,arm,s,q)for s in ('alternating','reversed','reloaded')])
        assert h[0]==h[1]==h[2]
    score(q)
