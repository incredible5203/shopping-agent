"""Replay each arm only while the historical model and store prefixes agree."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v
sys.path.insert(0,str(v.HERE.parent/'v5-plan'))
import history
import integrate
import variants as old

def exercise(arm,folder,paid):
    path=v.write(arm,Path(folder))
    prior=v.read(v.HERE.parent/'v6-build/out/distribution.json')
    ref=v.read(v.HERE.parent/'v5-build/out/source.json')
    def target(d,key):
        if key=='v4':
            p=Path(d)/'v4.py'
            p.write_text(old.control())
            return p
        assert key=='F7'
        return path
    identity=v.info(path.read_text())
    with patch.object(old,'write',target),patch.dict(old.DEPTH,{'F':old.DEPTH['L']}):
        traces=history.run(paid,folder,['F7'])['F7']
        assert traces==dict(prior['history'],sha256=identity['sha256'])
        controls=integrate.group(folder,['v4','F7'],paid,'F7')
    assert old.digest(controls['v4'])==ref['control_digest']
    result=controls['F7']
    for group in [result]+[r for r in result.values() if isinstance(r,dict) and 'sha256' in r]:
        assert group['sha256']==identity['sha256']
        group['sha256']=v.V5
    assert result['search']['bytes']==identity['bytes']
    result['search']['bytes']=ref['integrated']['search']['bytes']
    changes=[k for k in result if result[k]!=ref['integrated'][k]]
    assert not changes,changes
    assert old.digest(result)==prior['integrated_digest']
    return dict(arm=arm,**identity,unchanged_after_identity_normalization=sorted(result),
                digest=old.digest(result),changed=changes,history=traces,
                search=result['search']['passed'],choice=result['choice'],stock=result['stock']['passed'],
                builder=result['builder'])

if __name__=='__main__':
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder:
        print(json.dumps(exercise(sys.argv[1],folder,Path(sys.argv[2]).resolve()),indent=2,sort_keys=True))
