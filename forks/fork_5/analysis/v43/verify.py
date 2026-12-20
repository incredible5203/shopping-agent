"""Verify the frozen v43 release and both full replays against the original decision."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise43 as runs, panels43 as suite
from build43 import *

def unchanged():
    predecessor()
    keep=subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--','forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep=[p for p in keep if not p.endswith(('/agent.py','/dist/agent.py','fork_5/README.md')) or '/analysis/' in p]
    assert 'forks/fork_5/analysis/v43-plan/summary.json' in keep
    # Compare complete old directories and earlier releases with the decision.
    changes=subprocess.check_output(['git','diff','--name-only','--no-renames','-z',PLAN,'--','forks/fork_5/'],cwd=ROOT)
    modified=set(keep).intersection(changes.decode().split(chr(0)))
    assert not modified,sorted(modified)
    # Compare every numbered source and record in one Git transaction.
    paths=[FORK/f'agent_v{n}.{suffix}' for n in range(43) for suffix in ('py','json')]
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
    assert report['since_v42']==dict(reference=prior.SHA,changed=read('source.json')['changed'],unreachable=[])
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
    rec=read('../../agent_v43.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==43 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-20'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/'agent_v43.py' and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v42.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    build=rec['build_commit']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.iterdir()]:
        if path.is_file():assert not path.is_symlink() and git(build,path)==path.read_bytes(),path
    assert git(build,FORK/'agent.py')==(FORK/'agent_v43.py').read_bytes()

def trace_check():
    data=suite.expected()
    want=suite.old.expected()
    assert len(data)==48 and sum(r['records'] for r in suite.digests(data).values())==11961
    assert sum(v['records'] for k,v in data.items() if k.startswith('basket/'))==2560
    assert len(want)==41 and all(want[k]==data[k] for k in want if k not in ('turns','parsed','actions/parsed'))
    def wins(v):return sum(r['grade'] for r in v if r.get('score',1))
    parsed=data['parsed']
    assert len(parsed)==276 and wins(parsed.values())==103 and wins(want['parsed'].values())==85
    assert len(data['turns'])==670 and wins(data['turns'])==wins(want['turns'])==323
    changed={i for i in parsed if parsed[i]!=want['parsed'][i]}
    recovered={i for i in parsed if parsed[i]['grade']>want['parsed'][i]['grade']}
    assert recovered==set(data['new/trace'])=={i for i,r in want['parsed'].items() if r['observed'] and not r['grade']}
    assert len(recovered)==18 and changed==recovered|{'317','353'}
    assert {i for i,v in data['actions/parsed'].items() if v!=want['actions/parsed'][i]}=={'335','371'}
    for panel in ('parsed','turns'):
        a,b=want[panel],data[panel]
        for i in (a.keys() if panel=='parsed' else range(len(a))):
            x,y=a[i],b[i]
            assert x['first']==y['first'] and x['answer1']==y['answer1'] and x['grade']<=y['grade']
            assert y['steps']<=y['steps_allowed'] and y['contacts']<=x['contacts'] and y['micro']<=48855
    for i,seq in data['new/trace'].items():
        assert parsed[i]['actions']==sha(json.dumps(seq,sort_keys=True).encode())[:20]
        assert parsed[i]['amount']==2200 and seq[-1][0]=='SubmitOrder'
    for k,n,total in [('products',300,200),('language',432,120),('stop',96,16)]:
        src=suite.packed(k+'.json.xz')
        v=data['new/'+k]
        assert len(v)==n and wins(v)==total
        for x,y in zip(src['B'],v,strict=True):
            assert y['contacts']<=x['contacts'] and y['steps']<=y['steps_allowed'] and y['micro']<=48855
            if k=='stop' or not x.get('score',1):assert x==y
            else:assert y['grade']>=x['grade']
    tests=suite.rows('cases.csv')
    assert len(tests)==len(data['new/cases'])==519 and sum(int(d['valid']) for d in tests)==122
    for d,x,y in zip(tests,suite.packed('cases.json.xz')['B'],data['new/cases'],strict=True):
        if int(d['valid']):assert y['active']==[d['field']+': '+d['value']]
        else:assert x==y
    assert len(data['new/visits'])==72 and len(data['new/cold'])==2

def verify(name,live=False,full=False):
    assert __debug__ and Path.cwd()==ROOT
    assert source(name)==source('agent.py')==source('dist/agent.py')
    unchanged()
    trace_check()
    assert static()==read('source.json')
    checks=audit_inputs(live)
    rows=runs.expected()
    panels=suite.digests(suite.expected())
    assert len(rows)==243 and len(panels)==48
    assert all(v.get('equal') for k,v in rows.items() if k not in ('compare','history'))
    assert rows['history']['verified'] and rows['history']['checks']['strict_failures']==['earlier','edges','panel']
    assert rows['compare']['sha256']==SHA and rows['compare']['bytes']==SIZE
    assert rows['compare']['changed']==['Interview._state','Interview.hear_answer','Interview.send'] and not rows['compare']['new_matches']
    assert (Q/'inherited-TRVJ.json').read_bytes()==git(PLAN,Q/'inherited-TRVJ.json')
    assert (Q/'summary.json').read_bytes()==git(PLAN,Q/'summary.json')
    assert all(sha((FORK/p).read_bytes())==d for p,d in read('../v43-plan/summary.json')['inputs'].items())
    assert sum(v.get('normalized',False) for v in rows.values())==20
    for path,kind in [('agent.py','agent'),('dist/agent.py','dist')]:
        assert read(kind+'-tests.json')==dict(sha256=SHA,source=path,groups=rows)
        assert read(kind+'-panels.json')==dict(sha256=SHA,source=path,groups=panels)
    if full:assert runs.run(name)==rows
    if name=='agent_v43.py':frozen(checks)
    print('Verified',len(rows),'groups and',sum(v['records'] for k,v in panels.items() ),'records including nested checks per physical file',name,SIZE,SHA,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=SOURCES,default='agent_v43.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    args=arg.parse_args()
    verify(args.source,live=args.live,full=args.full)
