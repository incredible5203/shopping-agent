"""Refresh the shared gate and invoke its normal version writer on the verified build."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import FILES, HERE, actual, PIN, prior, v, stable_peer


def freeze():
    root=v.c.ROOT
    for name in ('agent_v28.py','agent_v28.json','dist/gate-v28.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    gate=Path('forks/fork_4/dist/gate-v29.json')
    target=v.c.FORK/'agent_v29.py'
    assert not any(p.exists() for p in (target,target.with_suffix('.json'),root/gate))
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        (folder/'out').mkdir()
        # With --preload the common runner waits for a source revision on stdin
        # while static peer fingerprints are computed. It rechecks changed peers.
        with patch.multiple(prior,HERE=folder,PIN=PIN,actual=actual,fingerprint=stable_peer):
            prior.run()
        report=folder/'out/build.json'
        data=v.c.read(report)
        assert data['ok'] and data['artifact_sha256']==PIN
        assert data['artifact']==str(FILES['distribution'].relative_to(root))
        for path in [*FILES.values(),HERE/'freeze.py',HERE/'out/verified.json',HERE/'out/build.json']:
            assert prior.committed('HEAD',path)==path.read_bytes()
        assert actual(FILES['source'])==actual(FILES['distribution'])
        verified=v.c.read(HERE/'out/verified.json')
        from runpy import run_path
        assert run_path(str(HERE/'verify.py'))['verify']()==verified
        assert verified['identity']['sha256']==PIN
        assert verified['retained']['panels_per_file']==121 and verified['release']=='hold'
        assert verified['independent']['files_equal'] and verified['independent']['new_adverse']==0
        assert data['compared']>=verified['identity']['shared_comparisons']
        assert all(v.c.sha256((HERE/k).read_bytes()).hexdigest()==digest
                   for k,digest in verified['evidence'].items())
        with (root/gate).open('xb') as f:
            f.write(report.read_bytes())
        args=SimpleNamespace(json=gate,version=29,
            label='Honor scoped buyer withdrawals and material choices, preserve requirements and verify approvals after grouped product reads')
        prior.builder.freeze(data,args)
        assert target.read_bytes()==FILES['source'].read_bytes()


if __name__=='__main__':
    freeze()
