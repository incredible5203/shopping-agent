"""Validate the exact source, gate inputs, behavioral evidence, version and build commit."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise12 as ex
from build12 import ROOT, FORK, SHA, SIZE, PREVIOUS, audit, gate9, source, delta

PLAN = '47017551b5a6ba06608b60fef222b50ecdf18d99'
FILES = ('gates.json','gate-inputs.json','allowlist.json','audit.json',
         'exercise12.py','independent.py','build12.py','verify.py','README.md',
         'independent.json','behavior.json')

def read(name):
    return json.loads((HERE/name).read_bytes())

def git(rev,path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def static(code,live):
    b = gate9.b
    b.use_line('fork_5')
    tree = ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    assert not b.new_identity(tree)[0]
    ex.load(code)
    gates,report,inputs = read('gates.json'),read('audit.json'),read('gate-inputs.json')
    assert gates['ok'] and gates['agent_main'] and gates['size_ok'] and gates['similarity_ok']
    assert gates['source_bytes']==gates['artifact_bytes']==report['bytes']==SIZE
    assert gates['artifact_sha256']==report['sha256']==inputs[gates['artifact']]==SHA
    assert len(inputs)==gates['compared']+1 and gates['compared']>0
    assert report['reference']==audit.digest((FORK/'agent_v0.py').read_bytes())
    assert report['total']==report['reachable']==1126
    assert report['since_v11']==delta() and report['since_v11']['reference']==PREVIOUS
    planned=ex.plan.read('inventory.json')['changed']
    assert report['since_v11']['changed']==planned
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    peers={p:r['sha256'] for r in report['comparisons'] for p in r['paths']}
    assert len(peers)==report['paths'] and len(set(peers.values()))==report['peers']==len(report['comparisons'])
    if live:
        current={str(p.relative_to(ROOT)):audit.digest(p.read_bytes()) for p in gate9.inputs()}
        actual={p:audit.digest(raw) for p,raw in audit.files()}
        assert current==inputs,current.items()^inputs.items()
        assert actual==peers,actual.items()^peers.items()
        print('Live peer inputs verified',len(peers),len(set(peers.values())),flush=True)
    return gates

def records():
    summary=read('behavior.json')
    assert summary['sha256']==SHA and summary['reference']==PREVIOUS
    assert summary['trial']==ex.plan.read('inventory.json')['sha256']
    assert summary['effects']==audit.digest((ex.plan.HERE/'effects.csv').read_bytes())
    assert summary['pairs']==3350 and sum(summary['schedules'].values())==2786
    projection=ex.plan.read('projection.json')
    assert summary['projections']==projection['counts']
    assert summary['digests']['projection']==ex.base.prior.digest(projection)
    study=ex.plan.read('study.json.xz')[ex.SELECTED]
    assert summary['study']=={k:len(rows) for k,rows in study.items()}
    assert summary['digests']['study']==ex.base.prior.digest(study)
    panels=ex.plan.read('panels.json.xz')
    assert set(panels)==set(summary['schedules'])
    for k,data in panels.items():
        assert summary['schedules'][k]==len(data[ex.SELECTED])
        assert summary['digests']['panel/'+k]==ex.base.prior.digest(data[ex.SELECTED])
    tail=summary['tail']
    assert tail['matched']==1079 and len(tail['changed_predicates'])==64
    assert tail['changed_predicates']==ex.plan.read('tail.json')['changed_predicates']
    ref=ex.plan.read(ex.HISTORY)
    assert set(summary['history'])==set(ref)
    for k,item in summary['history'].items():
        if k in ('edges','earlier'):
            assert not item['matched'] and item==ref[k]
        else:
            assert item['matched']
    extra=read('independent.json')
    assert extra['sha256']==SHA and extra['reference']==PREVIOUS
    assert summary['digests']['independent']==ex.base.prior.digest(extra)
    assert set(extra['trace']['visits'])==set(read('audit.json')['since_v11']['changed'])
    assert len(extra['cases'])==33 and len(extra['changed_from_trial'])==7
    assert {k:v['terminal'] for k,v in extra['mixed'].items()}==dict(v11=['pay'],v12=['pay'],**{'global':['leave']})

def verify(target,full,live,workers):
    code=source(target)
    assert source('agent.py')==source('dist/agent.py')==code
    assert git(PLAN,FORK/'agent.py')==git(PLAN,FORK/'dist/agent.py')==ex.plan.control.CONTROL
    gates=static(code,live)
    records()
    for n in range(12):
        for suffix in ('py','json'):
            prev=FORK/f'agent_v{n}.{suffix}'
            assert prev.read_bytes()==git(PLAN,prev)
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v11','forks/fork_5/analysis/v12-plan',
                    'forks/fork_5/analysis/v10-paid','forks/fork_5/analysis/v11-plan',
                    'forks/fork_5/update-plan-agent-v12-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if target=='agent_v12.py':
        rec=read('../../agent_v12.json')
        assert rec['version']==12 and rec['artifact']==dict(bytes=SIZE,sha256=SHA)
        assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
        assert ROOT/rec['version_file']==FORK/target and ROOT/rec['gates']['report']==HERE/'gates.json'
        assert set(rec['gates'])==set(read('../../agent_v11.json')['gates'])
        assert all(gates[k]==v for k,v in rec['gates'].items() if k!='report')
        assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
        for path in [FORK/'agent.py',FORK/'dist/agent.py',*(HERE/name for name in FILES)]:
            assert git(rec['build_commit'],path)==path.read_bytes(),path
        assert rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-18'
    if full:
        ex.replay(target,workers)
    else:
        assert ex.independent.evidence(code)==read('independent.json')
    print('Verified',target,SIZE,SHA)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=ex.SOURCES,default='agent_v12.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--workers',type=int,default=4)
    args=arg.parse_args()
    verify(args.source,args.full,args.live,args.workers)
