"""Verify the frozen v42 release and both full replays against the original decision."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise42 as runs, panels42 as suite
from build42 import *

def unchanged():
    predecessor()
    keep=subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--','forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep=[p for p in keep if not p.endswith(('/agent.py','/dist/agent.py','fork_5/README.md')) or '/analysis/' in p]
    assert 'forks/fork_5/analysis/v42-plan/summary.json' in keep
    # Compare complete old directories and earlier releases with the decision.
    changes=subprocess.check_output(['git','diff','--name-only','--no-renames','-z',PLAN,'--','forks/fork_5/'],cwd=ROOT)
    modified=set(keep).intersection(changes.decode().split(chr(0)))
    assert not modified,sorted(modified)
    # Compare every numbered source and record in one Git transaction.
    paths=[FORK/f'agent_v{n}.{suffix}' for n in range(42) for suffix in ('py','json')]
    specs=''.join(f'{PLAN}:{p.relative_to(ROOT)}\n' for p in paths).encode()
    records=subprocess.check_output(['git','cat-file','--batch'],cwd=ROOT,input=specs)
    pos=0
    for p in paths:
        end=records.index(b'\n',pos)
        oid,kind,size=records[pos:end].split()
        assert kind==b'blob' and not p.is_symlink()
        pos=end+1
        assert records[pos:pos+int(size)]==p.read_bytes(),p
        pos+=int(size)
        assert records[pos:pos+1]==b'\n'
        pos+=1
    assert pos==len(records)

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
    assert report['since_v41']==dict(reference=prior.SHA,changed=read('source.json')['changed'],unreachable=[])
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    assert all(not r.get('error') and not r['new_function_matches'] and not r['new_paragraph_matches'] for r in report['comparisons'])
    peers={path:r['sha256'] for r in report['comparisons'] for path in r['paths']}
    assert len(peers)==report['paths'] and len(set(peers.values()))==report['peers']==len(report['comparisons'])
    assert all(peers[p]==inputs[p] for p in peers.keys()&inputs.keys())
    # A peer may freeze a byte-identical copy after the two inspections.
    # Only a new numbered path with the same already measured distribution
    # qualifies. A changed distribution or a new program fails the live check.
    copies=read('peer-copies.json')
    for path,entry in copies.items():
        name=Path(path)
        dist=str(name.parent/'dist/agent.py')
        assert name.name.startswith('agent_v') and name.stem[7:].isdigit() and name.suffix=='.py'
        assert path not in inputs or path not in peers
        assert inputs.get(path,entry['sha256'])==peers.get(path,entry['sha256'])==entry['sha256']
        assert entry['distribution']==dist and entry['sha256']==inputs[dist]==peers[dist]
        assert dist.startswith('forks/fork_') and name.parent.parent==Path('forks')
        assert sha(git(entry['build'],ROOT/dist))==entry['sha256']
        inputs[path]=peers[path]=entry['sha256']
        if live:assert (ROOT/path).read_bytes()==(ROOT/dist).read_bytes()
    assert len(set(peers.values()))==report['peers']
    if live:
        gate.b.use_line('fork_5')
        current={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in gate.inputs()}
        actual={p:sha(raw) for p,raw in audit.files()}
        assert current==inputs,current.items()^inputs.items()
        assert actual==peers,actual.items()^peers.items()
    print('Compared',checks['compared'],report['paths'],report['peers'],'copies',len(copies),'live',live,flush=True)
    return checks

def frozen(checks):
    rec=read('../../agent_v42.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==42 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-20'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/'agent_v42.py' and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v41.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    build=rec['build_commit']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.iterdir()]:
        if path.is_file():assert not path.is_symlink() and git(build,path)==path.read_bytes(),path
    assert git(build,FORK/'agent.py')==(FORK/'agent_v42.py').read_bytes()

def trace_check():
    data=suite.expected()
    want=suite.old.expected()
    assert len(data)==41 and sum(r['records'] for r in suite.digests(data).values())==10522
    assert sum(v['records'] for k,v in data.items() if k.startswith('basket/'))==2560
    assert all(v==data[k] for k,v in want.items() if k not in ('turns','margin','parsed'))
    assert len(data['parsed'])==276 and sum(x['grade'] for x in data['parsed'].values())==85
    ids={int(i) for i,x in data['parsed'].items() if x!=want['parsed'][i]}
    assert ids=={301,304,313,337,340,349}
    for i in data['parsed']:
        x,y=want['parsed'][i],data['parsed'][i]
        assert all(x[k]==y[k] for k in ('first','second','answer1','answer2','contacts','calls'))
        if int(i) in ids:
            assert not x['grade'] and y['grade'] and x['amount']==1200 and y['amount']==2200
            assert y['steps']==x['steps']+4 and x['models'][:9]==y['models'][:9] and x['models'][9]!=y['models'][9]
            assert x['events'][-1]['active']==[] and len(y['events'][-1]['active'])==1
    assert sum(r['grade'] for r in data['turns'])==323 and len(data['turns'])==670
    assert sum(r['grade'] for r in data['cost'])==180 and len(data['cost'])==252
    assert sum(r['grade'] for r in data['conflict'])==48 and len(data['conflict'])==96
    assert sum(r['grade'] for r in data['fresh'] if r['score'])==106 and len(data['fresh'])==538
    for p in ('margin','parsed','conflict'):
        for i,actions in data['actions/'+p].items():
            r=data[p][i if p=='parsed' else int(i)]
            assert sha(json.dumps(actions,sort_keys=True).encode())[:20]==r['actions']
            assert [a[0] for a in actions].count('SubmitOrder')==1
    assert len(data['two sends'])==95 and len(data['new cues'])==139 and len(data['visit sequence'])==64
    assert sum(r['grade'] for r in data['margin'])==276
    assert sum(x!=y for x,y in zip(want['margin'],data['margin'],strict=True))==66
    assert all((x['lines'],x['amount'],x['end'],x['contacts'])==(y['lines'],y['amount'],y['end'],y['contacts'])
               for x,y in zip(want['margin'],data['margin'],strict=True))

def verify(name,live=False,full=False):
    assert __debug__ and Path.cwd()==ROOT
    assert source(name)==source('agent.py')==source('dist/agent.py')
    unchanged()
    trace_check()
    assert static()==read('source.json')
    checks=audit_inputs(live)
    rows=runs.expected()
    panels=suite.digests(suite.expected())
    assert len(rows)==243 and len(panels)==41
    assert all(v.get('equal') for k,v in rows.items() if k not in ('compare','history'))
    assert rows['history']['verified'] and rows['history']['checks']['strict_failures']==['earlier','edges','panel']
    assert rows['compare']['sha256']==SHA and rows['compare']['bytes']==SIZE
    assert rows['compare']['changed']==['Interview._state','Interview.hear_answer','Interview.send'] and not rows['compare']['new_matches']
    assert (Q/'inherited-G.json').read_bytes()==git(PLAN,Q/'inherited-G.json')
    assert (Q/'summary.json').read_bytes()==git(PLAN,Q/'summary.json')
    assert all(sha((FORK/p).read_bytes())==d for p,d in read('../v42-plan/summary.json')['inputs'].items())
    assert sum(v.get('normalized',False) for v in rows.values())==20
    for path,kind in [('agent.py','agent'),('dist/agent.py','dist')]:
        assert read(kind+'-tests.json')==dict(sha256=SHA,source=path,groups=rows)
        assert read(kind+'-panels.json')==dict(sha256=SHA,source=path,groups=panels)
    if full:assert runs.run(name)==rows
    if name=='agent_v42.py':frozen(checks)
    print('Verified',len(rows),'groups and',sum(v['records'] for k,v in panels.items() ),'records including nested checks per physical file',name,SIZE,SHA,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=SOURCES,default='agent_v42.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    args=arg.parse_args()
    verify(args.source,live=args.live,full=args.full)
