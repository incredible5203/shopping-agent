"""Verify the frozen v45 release and both full replays against the original decision."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exercise45 as runs, panels45 as suite
from build45 import *

def unchanged():
    predecessor()
    keep=subprocess.check_output(['git','ls-tree','-r','--name-only',PLAN,'--','forks/fork_5/'],cwd=ROOT).decode().splitlines()
    keep=[p for p in keep if not p.endswith(('/agent.py','/dist/agent.py','fork_5/README.md')) or '/analysis/' in p]
    assert 'forks/fork_5/analysis/v45-plan/summary.json' in keep
    # Compare complete old directories and earlier releases with the decision.
    changes=subprocess.check_output(['git','diff','--name-only','--no-renames','-z',PLAN,'--','forks/fork_5/'],cwd=ROOT)
    modified=set(keep).intersection(changes.decode().split(chr(0)))
    assert not modified,sorted(modified)
    # Compare every numbered source and record in one Git transaction.
    paths=[FORK/f'agent_v{n}.{suffix}' for n in range(45) for suffix in ('py','json')]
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
    assert report['since_v44']==dict(reference=prior.SHA,changed=read('source.json')['changed'],unreachable=[])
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
    rec=read('../../agent_v45.json')
    assert rec['artifact']==dict(bytes=SIZE,sha256=SHA)
    assert rec['version']==45 and rec['line']=='fork_5 (fork of MAGIC v3)' and rec['completed']=='2026-12-20'
    assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
    assert ROOT/rec['version_file']==FORK/'agent_v45.py' and ROOT/rec['gates']['report']==HERE/'gates.json'
    assert set(rec['gates'])==set(read('../../agent_v44.json')['gates'])
    assert all(checks[k]==v for k,v in rec['gates'].items() if k!='report')
    assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
    build=rec['build_commit']
    for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.iterdir()]:
        if path.is_file():assert not path.is_symlink() and git(build,path)==path.read_bytes(),path
    assert git(build,FORK/'agent.py')==(FORK/'agent_v45.py').read_bytes()

def trace_check():
    data=suite.expected()
    want=suite.old.expected()
    summary=read('../v45-plan/summary.json')
    assert summary['selected']==FINAL and summary['control']==prior.SHA and summary['sha256']==SHA
    assert len(data)==62 and sum(x['records'] for x in suite.digests(data).values())==21052
    assert {k for k in want if data[k]!=want[k]}=={'stop/orders','stop/probe'}
    assert sum(x!=y for k in ('stop/orders','stop/probe') for x,y in zip(want[k],data[k],strict=True))==144
    assert len(data['late/visits'])==120 and len(data['late/visible'])==2998
    assert not any(int(r[FINAL]) for r in data['late/visible'])
    orders=data['late/orders']
    b=suite.packed('orders.json.xz')['B']
    assert len(b)==len(orders)==480
    late=cancel=blocked=lost=0
    for x,y in zip(b,orders,strict=True):
        u,v=x['result'],y['result']
        assert u['first']==v['first'] and u['answer1']==v['answer1']
        assert v['steps']==len(y['tools'])<=v['steps_allowed'] and v['micro']<=48855 and v['end']!='open'
        assert v['actions']==sha(json.dumps(y['tools'],sort_keys=True).encode())[:20]
        if v['end']=='order':
            assert all(v[k]==u[k] for k in ('end','lines','amount','grade'))
        if u['grade']>v['grade']:lost+=1
        if not u['answer1']:assert x==y
        elif u['kind'] in ('must','after','before','require','get','need','ask','never','confirm','spelling'):
            assert v['end']=='decline'
            late+=u['end']=='order'
        elif u['kind'] in ('end','withdraw','cancellation','last','indirect','answer','answered'):
            assert v['contacts']==1 and not v['second']
            blocked+=bool(u['second'])
            if u['kind'] in ('end','withdraw','cancellation'):
                assert v['end']=='decline'
                cancel+=u['end']=='order'
        else:assert x==y
    assert (late,cancel,blocked,lost)==(128,12,100,96)
    assert sum(x['result']['grade'] for x in orders)==92
    assert len(data['late/signals'])==576 and len(data['late/receipts'])==135
    assert all(r['blocked'] and not r['old'] and r['paid']==r['proved'] for r in data['late/receipts'])
    assert sum(r['paid'] for r in data['late/receipts'])==21
    assert [r['event'] for r in data['late/changes'] if r['paid']]==['none','renew']
    assert len(data['late/path'])==64
    assert all(int(r['paid'])==(r['case']=='good' and r['available']=='1') for r in data['late/path'])

def verify(name,live=False,full=False):
    assert __debug__ and Path.cwd()==ROOT
    assert source(name)==source('agent.py')==source('dist/agent.py')
    unchanged()
    trace_check()
    assert static()==read('source.json')
    checks=audit_inputs(live)
    rows=runs.expected()
    panels=suite.digests(suite.expected())
    assert len(rows)==243 and len(panels)==62
    assert all(v.get('equal') for k,v in rows.items() if k not in ('compare','history'))
    assert rows['history']['verified'] and rows['history']['checks']['strict_failures']==['earlier','edges','panel']
    assert rows['compare']['sha256']==SHA and rows['compare']['bytes']==SIZE
    assert rows['compare']['changed']==['CartGate.keep_receipt', 'CartGate.order_signature', 'Request._state', 'Request.explicit_duties', 'Runtime.dispatch_issue', 'Runtime.note_seen'] and not rows['compare']['new_matches']
    assert (Q/'inherited-AGSCRTVN.json').read_bytes()==git(PLAN,Q/'inherited-AGSCRTVN.json')
    assert (Q/'summary.json').read_bytes()==git(PLAN,Q/'summary.json')
    assert all(sha((FORK/p).read_bytes())==d for p,d in read('../v45-plan/summary.json')['inputs'].items())
    assert sum(v.get('normalized',False) for v in rows.values())==22
    for path,kind in [('agent.py','agent'),('dist/agent.py','dist')]:
        assert read(kind+'-tests.json')==dict(sha256=SHA,source=path,groups=rows)
        assert read(kind+'-panels.json')==dict(sha256=SHA,source=path,groups=panels)
    if full:assert runs.run(name)==rows
    if name=='agent_v45.py':frozen(checks)
    print('Verified',len(rows),'groups and',sum(v['records'] for k,v in panels.items() ),'records including nested checks per physical file',name,SIZE,SHA,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=SOURCES,default='agent_v45.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    args=arg.parse_args()
    verify(args.source,live=args.live,full=args.full)
