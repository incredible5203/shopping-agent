"""Run the shared static gate on a disposable v9 path, without touching either v8 file."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import v9_arms as v
sys.path.insert(0,str(v.HERE.parent/'v6-build'))
import build as prior
builder=prior.builder

def run(arm):
    src=v.write(arm)
    info=v.c.info(src.read_text())
    assert info['usable']>=0
    setup=builder.use_line
    setup('fork_4')
    working=(builder.SOURCE,builder.DIST)
    assert all(f.read_bytes()==v.base().encode() for f in working)
    peers=set((builder.ROOT/'winners').rglob('agent.py'))
    peers.update(builder.ROOT/c['artifact'] for c in prior.read(builder.SIX)['candidates'])
    for line in builder.LINES:
        if line!='fork_4':
            folder=builder.ROOT/'forks'/line
            peers.update(folder.glob('agent_v*.py'))
            peers.add(folder/'dist/agent.py')
    with tempfile.TemporaryDirectory(dir=v.HERE) as work, ProcessPoolExecutor(max_workers=8) as pool:
        probe=Path(work)/'agent.py'
        report=v.LAB/(arm+'-gate.json')
        def use_trial(line):
            setup(line)
            assert line=='fork_4'
            builder.SOURCE=src
            builder.DIST=probe
        jobs={p:pool.submit(prior.fingerprint,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
        def features(path):
            if path not in jobs:
                return prior.features(path)
            before,fp=jobs[path].result()
            return fp if v.c.sha256(path.read_bytes()).digest()==before else prior.features(path)
        args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
        with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
            builder.main()
        gate=v.c.read(report)
        assert gate['ok'] and gate['artifact_sha256']==info['sha256']
        assert probe.read_bytes()==src.read_bytes()
        assert all(f.read_bytes()==v.base().encode() for f in working)
        del gate['artifact']
        gate.update(disposable=True,arm=arm)
        return gate

if __name__=='__main__':
    data=run(sys.argv[1])
    (v.LAB/(sys.argv[1]+'-scan.json')).write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
