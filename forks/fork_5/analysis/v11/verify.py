"""Validate the exact source, gate inputs, behavioral evidence, version and build commit."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise11 as ex
from build11 import ROOT, FORK, SHA, SIZE, PREVIOUS, audit, gate9, source, delta

PLAN = '100e7b151c69b9952b239cf9c69c9d6ba51e7794'
FILES = ('gates.json','gate-inputs.json','allowlist.json','audit.json',
         'exercise11.py','extra11.py','build11.py','verify.py','README.md',
         *(name+'.json' for name in ex.SUITES))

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
    assert report['total']==report['reachable']==1125
    assert report['since_v10']==delta() and report['since_v10']['reference']==PREVIOUS
    planned=ex.baseline.read('preserved-guide.json')['comparison']['changed']
    assert report['since_v10']['changed']==planned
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
    with patch.object(ex.ex.build,'SHA',SHA):
        for suite in ex.ex.PRIOR:
            assert read(suite+'.json')==ex.ex.expected(suite),suite
        for suite,n in zip(ex.ex.CURRENT,(105,57,216,69),strict=True):
            expected=ex.ex.expected(suite)
            assert read(suite+'.json')==dict(sha256=SHA,matched=n,digest=ex.prior.digest(expected))
    assert read('additional.json')==dict(read('../v10/additional.json'),sha256=SHA)
    assert read('restored.json')['matched']==8091 and read('panel.json')['matched']==2612
    panel=ex.baseline.read('panel.json.xz')
    for lane in ex.PANELS:
        ref=panel[lane][ex.FINAL]
        assert read(lane+'.json')==dict(sha256=SHA,matched=len(ref),digest=ex.prior.digest(ref))
    assert read('literal.json')['matched']==540
    assert read('checkout.json')['matched']==80
    assert set(read('checkout.json')['skipped_checks'])=={'two-left','two-sold','late'}
    contrast=read('contrasts.json')['checks']
    assert {k:v['matched'] for k,v in contrast.items()}==dict(prompt=42,revision=10,proposal=2)
    q=read('observations.json')['questions']
    assert len(q)==137 and [sum(v[i] for v in q.values()) for i in range(4)]==[137,5,47,42]
    extra=read('independent.json')
    assert extra['sha256']==SHA and extra['reference']==PREVIOUS
    changed=set(read('audit.json')['since_v10']['changed'])
    for k in ('eu','uk','fresh','stop','credit'):
        assert set(extra['cases'][k]['v11']['visits'])==changed
    for case in extra['cases'].values():
        r=case['v11']['record']
        assert r['end'] and r['terminal']==[r['outcome']] and r['paid']+r['unknown']<=48855

def verify(target,full,live,workers):
    code=source(target)
    assert source('agent.py')==source('dist/agent.py')==code
    gates=static(code,live)
    records()
    for n in range(11):
        for suffix in ('py','json'):
            prev=FORK/f'agent_v{n}.{suffix}'
            assert prev.read_bytes()==git(PLAN,prev)
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v10',
                    'forks/fork_5/analysis/v10-paid','forks/fork_5/analysis/v11-plan',
                    'forks/fork_5/update-plan-agent-v11-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if target=='agent_v11.py':
        rec=read('../../agent_v11.json')
        assert rec['version']==11 and rec['artifact']==dict(bytes=SIZE,sha256=SHA)
        assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
        assert ROOT/rec['version_file']==FORK/target and ROOT/rec['gates']['report']==HERE/'gates.json'
        assert all(gates[k]==v for k,v in rec['gates'].items() if k!='report')
        assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
        for path in [FORK/'agent.py',FORK/'dist/agent.py',*(HERE/name for name in FILES)]:
            assert git(rec['build_commit'],path)==path.read_bytes(),path
    def replay(suite):
        data=subprocess.check_output([sys.executable,'-IB',str(HERE/'exercise11.py'),suite,'--source',target],cwd=ROOT)
        assert data==(HERE/(suite+'.json')).read_bytes(),suite
        print('Reproduced',suite,flush=True)
    suites=ex.SUITES if full else ex.NEW
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(replay,suites))
    print('Verified',target,SIZE,SHA)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=ex.SOURCES,default='agent_v11.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--workers',type=int,default=4)
    args=arg.parse_args()
    verify(args.source,args.full,args.live,args.workers)
