"""Replay the v5 controls from actual local recordings and fixed offline fixtures."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiments as exp

P=exp.HERE.parent/'v5-plan'
sys.path.insert(0,str(P))
import variants as v
import history
import integrate


def audit(arm,paid):
    ref=v.read(exp.HERE.parent/'v5-build/out/source.json')
    v.e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as tmp:
        path=exp.write(tmp,arm)
        meta=exp.describe(arm)
        # F labels the neutral layout here. Observe all 24 existing selectors from v5.
        with patch.object(v,'write',exp.write), patch.dict(v.DEPTH,{'F':v.DEPTH['L']}):
            hist=history.run(paid,tmp,[arm])[arm]
        assert hist['sha256']==meta['sha256'] and len(hist['reach'])==24
        assert hist==dict(ref['execution'],sha256=meta['sha256'],reach=hist['reach'])
        delta={k:{'v5':ref['execution']['reach'][k], 'trial':x} for k,x in hist['reach'].items()
               if x!=ref['execution']['reach'][k]}
        print('selector delta',delta,flush=True,file=sys.stderr)
        panels=integrate.invoke(v.e.PREV/'panels.py',path,'--guards')
        assert panels['sha256']==meta['sha256']
        before=ref['panels']
        assert v.digest(panels['panels'])==before['digest']
        assert v.digest(panels['extra'])==before['extra']
        assert {k:v.digest(g) for k,g in panels['suites'].items()}==before['suites']
        assert panels['self_check']==v.read(P/'panels.json')['reference_suites']
        # The older comparison harness wants a pinned v4 control first.
        def fixture(folder,k):
            if k=='v4':
                raw=v.control()
                f=Path(folder)/'v4.py'
                f.write_text(raw)
                return f
            assert k==arm
            return path
        with patch.object(v,'write',fixture):
            whole=integrate.group(tmp,['v4',arm],paid,arm)
        assert v.digest(whole['v4'])==ref['control_digest']
        g=whole[arm]
        for info in (g,*(x for x in g.values() if isinstance(x,dict) and 'sha256' in x)):
            assert info['sha256']==meta['sha256']
            info['sha256']=exp.layout.PIN
        assert g['search']['bytes']==meta['bytes']
        g['search']['bytes']=899995
        changed=[k for k in g if g[k]!=ref['integrated'][k]]
        return dict(**meta,arm=arm,history=hist,selector_delta=delta,panels=before,integrated_digest=v.digest(g),
                    changed={k:g[k] for k in changed},equivalent=not changed)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(audit(sys.argv[1],Path(sys.argv[2]).resolve()),indent=2,sort_keys=True))
