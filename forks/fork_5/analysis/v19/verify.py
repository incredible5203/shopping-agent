"""Verify the frozen file, retained evidence, common build and independent inventory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build19 as b
import exercise19 as tests
import evidence19
from build19 import PLAN, SHA, SIZE, ROOT, FORK, SOURCES, audit, gate9, source, git, trial

def read(name):
    return json.loads((HERE/name).read_bytes())

def controls():
    with patch.object(trial,'pin',b.predecessor):
        assert trial.check()==b.reference('compare')['control']
    for n in range(19):
        for suffix in ('py','json'):
            path = FORK/f'agent_v{n}.{suffix}'
            assert path.read_bytes()==git(PLAN,path) and not path.is_symlink()
    retained = subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--',
                                        'forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep = [p for p in retained if '/analysis/' in p or '/update-plan-agent-' in p]
    assert 'forks/fork_5/analysis/v19-race58/summary.json' in keep
    subprocess.run(['git','diff','--quiet',PLAN,'--',*keep],check=True,cwd=ROOT)
    print('Verified prior releases, planning inputs and race archive',flush=True)

def gates(code,live):
    measured = b.static(code)
    assert measured==read('source.json')
    report = read('audit.json')
    checks = read('gates.json')
    inputs = read('gate-inputs.json')
    assert all(checks[k] for k in ('ok','agent_main','size_ok','similarity_ok'))
    assert not any(checks[k] for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert checks['artifact_bytes']==checks['source_bytes']==report['bytes']==SIZE
    assert checks['artifact_sha256']==report['sha256']==inputs[checks['artifact']]==SHA
    assert len(inputs)==checks['compared']+1 and checks['compared']>0
    assert report['reference']==audit.digest((FORK/'agent_v0.py').read_bytes())
    assert report['total']==report['reachable']==1130
    assert report['since_v18']==dict(reference=b.PREVIOUS,changed=measured['changed'],unreachable=[])
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    assert all(not r.get('error') and not r['new_function_matches'] and not r['new_paragraph_matches']
               for r in report['comparisons'])
    peers = {path:r['sha256'] for r in report['comparisons'] for path in r['paths']}
    assert len(peers)==report['paths'] and len(set(peers.values()))==report['peers']==len(report['comparisons'])
    assert all(peers[p]==inputs[p] for p in peers.keys()&inputs.keys())
    if live:
        current = {str(p.relative_to(ROOT)):audit.digest(p.read_bytes()) for p in gate9.inputs()}
        actual = {p:audit.digest(raw) for p,raw in audit.files()}
        assert current==inputs,current.items()^inputs.items()
        assert actual==peers,actual.items()^peers.items()
        print('Live peer inputs verified',len(peers),len(set(peers.values())),flush=True)
    return checks

def freeze(target,checks):
    rec = read('../../agent_v19.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==19 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-19'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/target and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v18.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    build = rec['build_commit']
    files = [FORK/'agent.py',FORK/'dist/agent.py']
    paths = subprocess.check_output(['git','ls-tree','-r','--name-only',build,'--',
                                     'forks/fork_5/analysis/v19/'],cwd=ROOT).decode().splitlines()
    files.extend(ROOT/name for name in paths)
    assert {HERE/'README.md',HERE/'verify.py',HERE/'behavior.json',
            *(HERE/'results'/(k+'.json.xz') for k in tests.GROUPS)}<=set(files)
    for path in files:
        assert not path.is_symlink() and git(build,path)==path.read_bytes(),path
    assert git(build,FORK/'agent.py')==(FORK/target).read_bytes()

def verify(target,full,live):
    assert Path.cwd()==ROOT
    code = source(target)
    assert source('agent.py')==source('dist/agent.py')==code
    controls()
    checks = gates(code,live)
    if full:tests.execute(target,tests.GROUPS,False)
    data = evidence19.report()
    assert data==read('behavior.json')
    assert data['sha256']==SHA and data['bytes']==SIZE
    print('Rechecked',len(tests.GROUPS),'groups',data['stores']['release']['outcomes'],data['history'])
    if target=='agent_v19.py':freeze(target,checks)
    print('Verified',target,SIZE,SHA)

if __name__=='__main__':
    assert __debug__
    arg = argparse.ArgumentParser()
    arg.add_argument('--source', choices=SOURCES, default='agent_v19.py')
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--live',action='store_true')
    args = arg.parse_args()
    verify(args.source,args.full,args.live)
