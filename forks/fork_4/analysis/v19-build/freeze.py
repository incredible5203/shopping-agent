"""Refresh the shared gate and invoke its normal version writer on the verified build."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import FILES, HERE, actual, plan, prior, v


def freeze():
    root=v.c.ROOT
    for name in ('agent_v18.py','agent_v18.json','dist/gate-v18.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    gate=Path('forks/fork_4/dist/gate-v19.json')
    target=v.c.FORK/'agent_v19.py'
    assert not any(p.exists() for p in (target,target.with_suffix('.json'),root/gate))
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        (folder/'out').mkdir()
        # With --preload the common runner waits for a source revision on stdin
        # while static peer fingerprints are computed. It rechecks changed peers.
        with patch.multiple(prior,HERE=folder,PIN=plan.PIN,actual=actual):
            prior.run()
        report=folder/'out/build.json'
        data=v.c.read(report)
        assert data['ok'] and data['artifact_sha256']==plan.PIN
        assert data['artifact']==str(FILES['distribution'].relative_to(root))
        for path in [*FILES.values(),HERE/'out/verified.json',HERE/'out/build.json']:
            assert prior.committed('HEAD',path)==path.read_bytes()
        assert actual(FILES['source'])==actual(FILES['distribution'])
        verified=v.c.read(HERE/'out/verified.json')
        assert verified['identity']['sha256']==plan.PIN
        assert data['compared']>=verified['identity']['shared_comparisons']
        assert all(v.c.sha256((HERE/k).read_bytes()).hexdigest()==digest
                   for k,digest in verified['evidence'].items())
        with (root/gate).open('xb') as f:
            f.write(report.read_bytes())
        args=SimpleNamespace(json=gate,version=19,
            label='Check displayed claims, keep consecutive replies attached to the offer and verify delivery separately from total')
        prior.builder.freeze(data,args)
        assert target.read_bytes()==FILES['source'].read_bytes()


if __name__=='__main__':
    freeze()
