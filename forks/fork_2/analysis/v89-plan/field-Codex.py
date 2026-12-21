"""Measure the joint trial in the independent field catalog in two different orders."""
import json,sys,runpy,lzma
from collections import Counter
from pathlib import Path
from multiprocessing import get_context
J=Path(__file__).resolve().parent
B=J.parent/'v88-build'
M=runpy.run_path(str(B/'meridian-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
pack,sha=M['pack'],M['sha']
def run(job):return M['execute'](job)
def score(q):
    blob=(B/'meridian-Codex.json.xz').read_bytes()
    base=json.loads(lzma.decompress(blob))
    cs,b=base['cases'],base['rows']['v88']
    assert len(b)==len(cs)==3072 and cs==json.loads(pack(M['contracts']()))
    path=q/'field-Codex.json.xz'
    if q!=J:
        raw=(q/'joint89-alternating.json').read_bytes()
        assert raw==(q/'joint89-reversed.json').read_bytes()
        rows=json.loads(raw)
        assert b.keys()==rows.keys()
        path.write_bytes(lzma.compress(pack({k:v for k,v in rows.items()if v!=b[k]}),preset=4))
    rows=b|json.loads(lzma.decompress(path.read_bytes()))
    groups={}
    for k,c in cs.items():
        a,r=b[k],rows[k]
        x,y=[M['issues'](c,z)for z in (a,r)]
        assert set(y)<=set(x)and a['contacts']==r['contacts']and a['local']==r['local'],k
        assert all(v<=a['effort'][f]for f,v in r['effort'].items()),k
        assert all(v==a['result'][f]or v==c['expected'][f]for f,v in r['result'].items()),k
        assert r['actions']==a['actions']or x and not y,k
        for g in ('all',*k.split('/')):
            groups.setdefault(g,Counter()).update(total=1,correct=int(not y),gains=int(bool(x)and not y),changed=int(r!=a),
                  actions=int(a['actions']!=r['actions']),charges=int('unapproved charge'in y),edits=int('forbidden edits'in y),missed=int('missed order'in y))
    result=dict(program=T['meta'](T['build']('joint89')),archive=sha(path.read_bytes()),baseline=sha(blob),records=sha(pack(rows)),groups=groups)
    f=q/'field-Codex.json'
    if q==J:assert json.loads(pack(result))==json.loads(f.read_bytes())
    else:f.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    print(groups['all'])
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        path=q/'arms/joint89.py'
        assert path.read_text()==T['build']('joint89')
        with get_context('fork').Pool(2)as pool:h=pool.map(run,[(path,'joint89',s,q)for s in ('alternating','reversed')])
        assert h[0]==h[1]
    score(q)
