"""Verify inputs, exact output bytes, behavior and the immutable build reference."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise13 as tests
from build13 import (PLAN, SHA, SIZE, PREVIOUS, ROOT, FORK, FINAL, SOURCES,
                     audit, gate9, source, static, delta, amend, variant)
from exclusion13 import stats, panel

FILES = ('build13.py','exercise13.py','exclusion13.py','verify.py','source.json',
         'gates.json','gate-inputs.json','audit.json','behavior.json',
         'allowlist.json','exclusions.json.xz','README.md')

def read(name):
    return json.loads((HERE/name).read_bytes())

def git(rev,path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def controls():
    previous = (FORK/'agent_v12.py').read_bytes()
    assert audit.digest(previous) == PREVIOUS
    for target in ('agent.py','dist/agent.py'):
        assert git(PLAN,FORK/target) == previous
    for n in range(13):
        for suffix in ('py','json'):
            path = FORK/f'agent_v{n}.{suffix}'
            assert path.read_bytes()==git(PLAN,path) and not path.is_symlink()
    retained = [str(d.relative_to(ROOT)) for d in (FORK/'analysis').iterdir() if d.name!='v13']
    retained += [str(p.relative_to(ROOT)) for p in FORK.glob('update-plan-agent-*.md')]
    subprocess.run(['git','diff','--quiet',PLAN,'--',*retained],check=True,cwd=ROOT)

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
    assert report['total']==report['reachable']==1126 and report['since_v12']==delta()
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    peers={path:r['sha256'] for r in report['comparisons'] for path in r['paths']}
    assert len(peers)==report['paths'] and len(set(peers.values()))==report['peers']==len(report['comparisons'])
    if live:
        current = {str(p.relative_to(ROOT)):audit.digest(p.read_bytes()) for p in gate9.inputs()}
        actual = {p:audit.digest(raw) for p,raw in audit.files()}
        assert current==inputs, current.items()^inputs.items()
        assert actual==peers, actual.items()^peers.items()
        print('Live peer inputs verified',len(peers),len(set(peers.values())),flush=True)
    return checks

def behavior(code,full):
    saved = read('behavior.json')
    reg,cross,special = tests.references()
    ref = {**reg[FINAL],**special}
    expected = deepcopy(ref)
    tests.rebind(expected,{**saved['history'],'tail':saved['tail']})
    reg[FINAL] = {k:expected[k] for k in reg[FINAL]}
    special = {k:expected[k] for k in special}
    assert saved == tests.evidence(reg,cross,special)
    assert saved['pairs']==3559 and len(saved['schedules'])==12 and sum(saved['schedules'].values())==2786
    assert saved['projection']==dict(simplified=14,total=137)
    assert saved['independent']==34 and saved['tail']['matched']==1079
    for arm,entry in special['exclusions'].items():
        assert len(entry['cases'])==74 and entry['stats']==stats(entry['cases'])
    chosen=special['exclusions']['guarded']['cases']
    assert all(r['outcome']==('pay' if r['supported'] else 'leave') for r in chosen.values())
    assert sum(r['supported'] for r in chosen.values())==18
    if not full:
        assert panel(code)==chosen

def freeze(target,checks):
    rec = read('../../agent_v13.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==13 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-18'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/target and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v12.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*(HERE/name for name in FILES)]:
        assert git(rec['build_commit'],path)==path.read_bytes(),path
    assert git(rec['build_commit'],FORK/'agent.py')==(FORK/target).read_bytes()

def verify(target,full,live,workers):
    code = source(target)
    assert source('agent.py')==source('dist/agent.py')==code==amend(variant(FINAL))
    controls()
    checks = gates(code,live)
    behavior(code,full)
    if target=='agent_v13.py':
        freeze(target,checks)
    if full:
        tests.replay(target,workers)
    print('Verified',target,SIZE,SHA)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--source', choices=SOURCES, default='agent_v13.py')
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--workers',type=int,default=4)
    args=arg.parse_args()
    verify(args.source,args.full,args.live,args.workers)
