"""Reapply the exact earlier 3-turn buyer contracts to the proposed program."""
from pathlib import Path
import runpy,lzma,json,sys
from collections import Counter
J=Path(__file__).resolve().parent
P=J.parent/'v100-plan'
W=runpy.run_path(str(P/'follow-Codex.py'))
T,H,pack,sha=[W[k]for k in ('T','H','pack','sha')]
def check(q):
    source=P/'follow-Codex.json.xz'
    assert sha(source.read_bytes())==json.loads((P/'follow-Codex.json').read_bytes())['archive']
    original=json.loads(lzma.decompress(source.read_bytes()))
    cs=original['inputs']
    assert cs==json.loads(pack(W['cases']()))
    old=original['rows']['reply']
    prior=J.parent/'v102-plan/follow-Codex.json'
    ref=json.loads(prior.read_bytes())
    previous=prior.with_suffix('.json.xz').read_bytes()
    assert sha(previous)==ref['archive']
    old.update(json.loads(lzma.decompress(previous)))
    assert sha(pack(old))==ref['observed']
    new=q/'arms/scoped.py'
    meta=json.loads((q/'meta.json').read_bytes())['scoped']
    assert sha(new.read_bytes())==meta['sha256']
    pair=H['FIX']['load'](str(new))
    observed=json.loads(pack({k:H['visit'](pair,c)for k,c in cs.items()}))
    stats=T['assess'](cs,old,observed)
    diff={k:r for k,r in observed.items()if r!=old[k]}
    print(len(cs),len(diff),stats['adverse'][:2],list(diff)[:2],flush=True)
    assert not stats['adverse']
    fields=Counter(f for k,r in diff.items()for f,v in r.items()if v!=old[k][f])
    print(fields,flush=True)
    for k,r in diff.items():
        assert r['result']==old[k]['result'] and r['contacts']==old[k]['contacts']
        assert r['effort']==old[k]['effort']
    data=lzma.compress(pack(diff),preset=3)
    report=dict(archive=sha(data),program=meta,total=len(cs),changed=len(diff),fields=fields,
                baseline=sha(pack(old)),observed=sha(pack(observed)),stats=stats)
    return data,json.loads(pack(report))
if __name__=='__main__':
    data,r=check(Path(sys.argv[1]))
    f=J/'follow-Codex.json'
    delta=J/'follow-Codex.json.xz'
    if '--capture'in sys.argv:
        delta.write_bytes(data)
        f.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert json.loads(f.read_bytes())==r and delta.read_bytes()==data
