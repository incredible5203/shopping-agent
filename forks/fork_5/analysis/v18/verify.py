"""Verify inputs, exact output bytes, behavior and the immutable build reference."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise18 as tests
from build18 import (PLAN, SHA, SIZE, PREVIOUS, ROOT, FORK, SOURCES,
                     audit, gate9, source, static, delta, plan)

FILES = ('peer-copies.json','sync18.py','hold18.py','build18.py','exercise18.py','verify.py','source.json',
         'gates.json','gate-inputs.json','audit.json','behavior.json','allowlist.json',
         'README.md',*(g+'.json.xz' for g in tests.GROUPS))

def read(name):
    return json.loads((HERE/name).read_bytes())

def git(rev,path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def controls():
    previous = (FORK/'agent_v17.py').read_bytes()
    assert audit.digest(previous) == PREVIOUS
    for target in ('agent.py','dist/agent.py'):
        assert git(PLAN,FORK/target) == previous
    for n in range(18):
        for suffix in ('py','json'):
            path = FORK/f'agent_v{n}.{suffix}'
            assert path.read_bytes()==git(PLAN,path) and not path.is_symlink()
    retained = subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--',
                                        'forks/fork_5/analysis','forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep = [p for p in retained if '/analysis/' in p or '/update-plan-agent-' in p]
    assert 'forks/fork_5/analysis/v18-plan/summary.json' in keep
    subprocess.run(['git','diff','--quiet',PLAN,'--',*keep],check=True,cwd=ROOT)

def gates(code,live):
    assert static(code) == read('source.json')
    report = read('audit.json')
    checks = read('gates.json')
    inputs = read('gate-inputs.json')
    assert all(checks[k] for k in ('ok','agent_main','size_ok','similarity_ok'))
    assert not any(checks[k] for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert checks['artifact_bytes']==checks['source_bytes']==report['bytes']==SIZE
    assert checks['artifact_sha256']==report['sha256']==inputs[checks['artifact']]==SHA
    assert len(inputs)==checks['compared']+1 and checks['compared']>0
    assert report['reference']==audit.digest((FORK/'agent_v0.py').read_bytes())
    assert report['total']==report['reachable']==1129 and report['since_v17']==delta()
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    peers={path:r['sha256'] for r in report['comparisons'] for path in r['paths']}
    assert len(peers)==report['paths'] and len(set(peers.values()))==report['peers']==len(report['comparisons'])
    copies = read('peer-copies.json')
    for path,original in copies.items():
        assert path not in inputs and original in inputs
        assert Path(path).parent==Path(original).parents[1] and original.endswith('/dist/agent.py')
        assert peers[path]==peers[original]==inputs[original]
        if live:
            assert (ROOT/path).read_bytes()==(ROOT/original).read_bytes()
    audited={**inputs,**{path:inputs[original] for path,original in copies.items()}}
    if live:
        current = {str(p.relative_to(ROOT)):audit.digest(p.read_bytes()) for p in gate9.inputs()}
        actual = {p:audit.digest(raw) for p,raw in audit.files()}
        assert current==audited, current.items()^audited.items()
        assert actual==peers, actual.items()^peers.items()
        print('Live peer inputs verified',len(peers),len(set(peers.values())),flush=True)
    assert all(peers[p]==inputs[p] for p in peers.keys()&inputs.keys())
    return checks

def freeze(target,checks):
    rec = read('../../agent_v18.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==18 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-19'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/target and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v17.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*(HERE/name for name in FILES)]:
        assert git(rec['build_commit'],path)==path.read_bytes(),path
    assert git(rec['build_commit'],FORK/'agent.py')==(FORK/target).read_bytes()

def verify(target,full,live):
    code = source(target)
    assert source('agent.py')==source('dist/agent.py')==code==plan.variant('QPLNESGM')
    controls()
    checks = gates(code,live)
    tests.verify(target,full)
    if target=='agent_v18.py':
        freeze(target,checks)
    print('Verified',target,SIZE,SHA)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--source', choices=SOURCES, default='agent_v18.py')
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--live',action='store_true')
    args=arg.parse_args()
    verify(args.source,args.full,args.live)
