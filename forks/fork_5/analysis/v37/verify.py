"""Verify the frozen v37 release and both full replays against the original decision."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise37 as runs
from build37 import *

def unchanged():
    predecessor()
    keep=subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--','forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep=[p for p in keep if not p.endswith(('/agent.py','/dist/agent.py','fork_5/README.md')) or '/analysis/' in p]
    assert 'forks/fork_5/analysis/v37-plan/summary.json' in keep
    # Compare complete old directories and earlier releases with the decision.
    changes=subprocess.check_output(['git','diff','--name-only','--no-renames','-z',PLAN,'--','forks/fork_5/'],cwd=ROOT)
    modified=set(keep).intersection(changes.decode().split(chr(0)))
    assert not modified,sorted(modified)
    for n in range(37):
        for suffix in ('py','json'):
            p=FORK/f'agent_v{n}.{suffix}'
            assert not p.is_symlink() and p.read_bytes()==git(PLAN,p)

def audit_inputs(live):
    checks=read('gates.json')
    report=read('audit.json')
    inputs=read('gate-inputs.json')
    assert all(checks[k] for k in ('ok','agent_main','size_ok','similarity_ok'))
    assert not any(checks[k] for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert checks['artifact_bytes']==checks['source_bytes']==report['bytes']==SIZE
    assert checks['artifact_sha256']==report['sha256']==inputs[checks['artifact']]==SHA
    assert len(inputs)==checks['compared']+1 and checks['compared']>0
    assert report['reference']==sha((FORK/'agent_v0.py').read_bytes())
    assert report['total']==report['reachable']==1138
    assert report['since_v36']==dict(reference=prior.SHA,changed=read('source.json')['changed'],unreachable=[])
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    assert all(not r.get('error') and not r['new_function_matches'] and not r['new_paragraph_matches'] for r in report['comparisons'])
    peers={path:r['sha256'] for r in report['comparisons'] for path in r['paths']}
    assert len(peers)==report['paths'] and len(set(peers.values()))==report['peers']==len(report['comparisons'])
    assert all(peers[p]==inputs[p] for p in peers.keys()&inputs.keys())
    # Other lines may freeze an exact copy of a distribution during comparison.
    # Require both its own independent audit record and the matching build input.
    copies=read('peer-copies.json')
    for path,dist in copies.items():
        assert path not in inputs and path.startswith('forks/') and Path(path).name.startswith('agent_v')
        assert str(Path(path).parent/'dist/agent.py')==dist
        assert peers[path]==peers[dist]==inputs[dist]
    if live:
        gate.b.use_line('fork_5')
        current={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in gate.inputs()}
        actual={p:sha(raw) for p,raw in audit.files()}
        for path,dist in copies.items():
            assert (ROOT/path).read_bytes()==(ROOT/dist).read_bytes()
            inputs[path]=inputs[dist]
        assert current==inputs,current.items()^inputs.items()
        assert actual==peers,actual.items()^peers.items()
    print('Compared',checks['compared'],report['paths'],report['peers'],'live',live,flush=True)
    return checks

def frozen(checks):
    rec=read('../../agent_v37.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==37 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-20'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/'agent_v37.py' and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v36.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    build=rec['build_commit']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.iterdir()]:
        if path.is_file():assert not path.is_symlink() and git(build,path)==path.read_bytes(),path
    assert git(build,FORK/'agent.py')==(FORK/'agent_v37.py').read_bytes()

def verify(name,live=False,full=False):
    assert __debug__ and Path.cwd()==ROOT
    assert source(name)==source('agent.py')==source('dist/agent.py')
    unchanged()
    assert static()==read('source.json')
    checks=audit_inputs(live)
    rows={k:runs.digest(k,runs.expected(k)) for k in runs.GROUPS+runs.EXTRA}
    for path,kind in [('agent.py','agent'),('dist/agent.py','dist')]:
        assert read(kind+'-tests.json')==dict(sha256=SHA,source=path,groups=rows)
    resumed=read('dist-resume.json')
    assert resumed['source']=='dist/agent.py' and resumed['sha256']==SHA
    before,after=resumed['completed'],resumed['replayed']
    assert len(before)==219 and len(after)==12 and set(before).isdisjoint(after)
    assert set(before).union(after)==rows.keys()
    assert all(rows[k]['digest'][:12]==v for k,v in before.items())
    if full:assert runs.run(name,runs.order()+list(runs.EXTRA))==rows
    if name=='agent_v37.py':frozen(checks)
    print('Verified',len(rows),'groups on both files',name,SIZE,SHA,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=SOURCES,default='agent_v37.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    args=arg.parse_args()
    verify(args.source,live=args.live,full=args.full)
