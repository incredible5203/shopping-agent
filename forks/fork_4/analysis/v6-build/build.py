"""Run the shared --all-public builder with concurrent static reads of archived peers."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from v6_steps import FILES, HERE, PIN, actual, committed, exp, read
sys.path.insert(0,str(exp.layout.ROOT/'forks/fork_1'))
import build_fork as builder

features=builder.features


def fingerprint(path):
    before=sha256(path.read_bytes()).digest()
    result=features(path)
    assert sha256(path.read_bytes()).digest()==before
    return before,result


def run():
    assert __debug__
    source,dist=FILES
    report=HERE/'out/build.json'
    roots=set((builder.ROOT/'winners').rglob('agent.py'))
    roots.update(builder.ROOT/c['artifact'] for c in read(builder.SIX)['candidates'])
    for line in builder.LINES:
        if line!='fork_4':
            base=builder.ROOT/'forks'/line
            roots.update(base.glob('agent_v*.py'))
            roots.add(base/'dist/agent.py')
    roots=sorted(roots-{source,dist},key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)
    # Only the shared builder chooses which comparisons count. Do not retain or
    # reuse fingerprints across runs. Recompute any input changed during a run.
    with ProcessPoolExecutor(max_workers=9) as pool:
        jobs={p:pool.submit(fingerprint,p) for p in roots}
        if sys.argv[1:]==['--preload']:
            # The archived peer fingerprints are independent of the working source.
            approved=input('Enter the committed source revision to build: ').strip()
            assert len(approved)==40 and committed(approved,source)==committed('HEAD',source)
        assert actual(source).encode()==committed('HEAD',source)
        def fetch(path):
            if path not in jobs:
                return features(path)
            before,result=jobs[path].result()
            return result if sha256(path.read_bytes()).digest()==before else features(path)
        args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
        with patch.object(builder,'features',fetch),patch.object(sys,'argv',args):
            builder.main()
    gate=read(report)
    assert gate['ok'] and gate['artifact_sha256']==PIN
    assert actual(source)==actual(dist)


if __name__=='__main__':
    run()
