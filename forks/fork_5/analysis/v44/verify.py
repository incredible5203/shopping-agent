"""Verify the frozen v44 release and both full replays against the original decision."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise44 as runs, panels44 as suite
from build44 import *

def unchanged():
    predecessor()
    keep=subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--','forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep=[p for p in keep if not p.endswith(('/agent.py','/dist/agent.py','fork_5/README.md')) or '/analysis/' in p]
    assert 'forks/fork_5/analysis/v44-plan/summary.json' in keep
    # Compare complete old directories and earlier releases with the decision.
    changes=subprocess.check_output(['git','diff','--name-only','--no-renames','-z',PLAN,'--','forks/fork_5/'],cwd=ROOT)
    modified=set(keep).intersection(changes.decode().split(chr(0)))
    assert not modified,sorted(modified)
    # Compare every numbered source and record in one Git transaction.
    paths=[FORK/f'agent_v{n}.{suffix}' for n in range(44) for suffix in ('py','json')]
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
    assert report['since_v43']==dict(reference=prior.SHA,changed=read('source.json')['changed'],unreachable=[])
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
    rec=read('../../agent_v44.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==44 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-20'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/'agent_v44.py' and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v43.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    build=rec['build_commit']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.iterdir()]:
        if path.is_file():assert not path.is_symlink() and git(build,path)==path.read_bytes(),path
    assert git(build,FORK/'agent.py')==(FORK/'agent_v44.py').read_bytes()

def trace_check():
    data=suite.expected()
    want=suite.old.expected()
    summary=read('../v44-plan/summary.json')
    assert summary['selected']==FINAL and summary['sha256']==SHA and summary['control']==prior.SHA
    assert len(data)==55 and sum(r['records'] for r in suite.digests(data).values())==16659
    assert sum(v['records'] for k,v in data.items() if k.startswith('basket/'))==2560
    assert len(want)==48 and {k for k in want if data[k]!=want[k]}=={'parsed','turns','new/stop'}
    for k,count,lost,removed in [('parsed',12,3,6),('turns',18,6,12),('new/stop',24,6,24)]:
        before,after=want[k],data[k]
        ids=before.keys() if k=='parsed' else range(len(before))
        diffs=[(before[i],after[i]) for i in ids if before[i]!=after[i]]
        assert len(diffs)==count and sum(x['grade'] for x,y in diffs)==lost
        assert sum(x['contacts']-y['contacts'] for x,y in diffs)==removed
        for x,y in diffs:
            assert x['first']==y['first'] and x['answer1']==y['answer1']
            assert y['contacts']==1 and y['end']=='decline' and not y['grade']
            assert not x['grade'] or x['second']
    result=suite.packed('orders.json.xz')
    orders=data['stop/orders']
    assert len(orders)==488 and [r['result'] for r in orders[:96]]==data['new/stop']
    checks=['stop','stop2','stop3','again','further','curly','messages','polite']
    seen=removed=holds=lost=unresolved=0
    for i,(before,after) in enumerate(zip(result['B'],orders,strict=True)):
        x,y=before['result'],after['result']
        assert len(after['tools'])==y['steps']<=y['steps_allowed'] and y['micro']<=48855
        assert sha(json.dumps(after['tools'],sort_keys=True).encode())[:20]==y['actions']
        if not x['answer1'] or x['kind'] not in checks:assert before==after
        else:
            assert y['contacts']==1 and not y['second'] and y['end']!='open'
            seen+=1
            removed+=x['contacts']-1
            if after['marks'][0]['held']:
                holds+=1
                unresolved+=x['end']=='order'
                assert y['end']=='decline' and not any(k in ('ItemStash','SubmitOrder') for k,v in after['tools'])
        if x['grade']>y['grade']:
            assert x['second'] and y['contacts']==1
            lost+=1
        if i>=440:assert x['grade']==y['grade']==1 and x['lines']==y['lines']
    assert (seen,removed,holds,lost,unresolved)==(228,212,144,70,120)
    states=data['stop/states']
    assert len(states)==512 and sum(r['held'] for r in states)==45
    duties=data['stop/duties']
    assert len(duties)==384 and sum(r['sent'] for r in duties if r['kind']!='local')==16
    assert len(data['stop/visits'])==80 and len(data['stop/twins'])==12 and len(data['stop/probe'])==224
    assert len(data['stop/visible'])==2998 and not any(int(r[FINAL]) for r in data['stop/visible'])
    assert len(summary['prior']['line_checks'])==2 and all(r=={'Runtime.act':12,'Runtime.dispatch_issue':11}
            for r in summary['prior']['line_checks'].values())

def verify(name,live=False,full=False):
    assert __debug__ and Path.cwd()==ROOT
    assert source(name)==source('agent.py')==source('dist/agent.py')
    unchanged()
    trace_check()
    assert static()==read('source.json')
    checks=audit_inputs(live)
    rows=runs.expected()
    panels=suite.digests(suite.expected())
    assert len(rows)==243 and len(panels)==55
    assert all(v.get('equal') for k,v in rows.items() if k not in ('compare','history'))
    assert rows['history']['verified'] and rows['history']['checks']['strict_failures']==['earlier','edges','panel']
    assert rows['compare']['sha256']==SHA and rows['compare']['bytes']==SIZE
    assert rows['compare']['changed']==['Ending.finish', 'Loom.turn_open', 'Request._state', 'Runtime.act', 'Runtime.dispatch_issue', 'Runtime.note_seen'] and not rows['compare']['new_matches']
    assert (Q/'inherited-QLRS.json').read_bytes()==git(PLAN,Q/'inherited-QLRS.json')
    assert (Q/'summary.json').read_bytes()==git(PLAN,Q/'summary.json')
    assert all(sha((FORK/p).read_bytes())==d for p,d in read('../v44-plan/summary.json')['inputs'].items())
    assert sum(v.get('normalized',False) for v in rows.values())==22
    for path,kind in [('agent.py','agent'),('dist/agent.py','dist')]:
        assert read(kind+'-tests.json')==dict(sha256=SHA,source=path,groups=rows)
        assert read(kind+'-panels.json')==dict(sha256=SHA,source=path,groups=panels)
    if full:assert runs.run(name)==rows
    if name=='agent_v44.py':frozen(checks)
    print('Verified',len(rows),'groups and',sum(v['records'] for k,v in panels.items() ),'records including nested checks per physical file',name,SIZE,SHA,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=SOURCES,default='agent_v44.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    args=arg.parse_args()
    verify(args.source,live=args.live,full=args.full)
