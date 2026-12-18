"""Verify the frozen fork, previous objects, branch coverage and deterministic results."""
import ast,sys,subprocess,hashlib,argparse,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'forks/fork_1')]
import build_fork as builder
import exercise9 as ex
PLAN='6d90bdbda4584387cde390dd69b39d83e66157fb'
SHA=ex.SHA
FILES=('gates.json','gate9.py','gate-inputs.json','allowlist.json','audit.json','checks.json','panel.json','restored.json','additional.json',
       'preserved.json','exercise9.py','extra9.py','compare.py','verify.py','README.md')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def read(name):return json.loads((HERE/name).read_bytes())
def git(rev,path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def verify(source,full=False,live=False,workers=2):
    code=ex.source(source)
    raw=code.encode()
    assert len(raw)<900000 and ex.o.SOURCE==git(PLAN,FORK/'agent_v8.py')
    for path in ('agent.py','dist/agent.py'):assert ex.source(path)==code
    builder.use_line('fork_5')
    tree=ast.parse(code)
    assert not builder.security(tree)+builder.dunder_strings(tree)+builder.identities(code)+builder.explanatory_text(code)
    assert not builder.new_identity(tree)[0]
    ex.load(code)
    gate,audit=read('gates.json'),read('audit.json')
    assert gate['ok'] and gate['agent_main'] and gate['size_ok'] and gate['compared']>0
    inputs=read('gate-inputs.json')
    assert inputs[gate['artifact']]==SHA and len(inputs)==gate['compared']+1
    assert gate['artifact_bytes']==audit['bytes']==len(raw)
    assert gate['artifact_sha256']==audit['sha256']==SHA
    assert audit['reference']==digest((FORK/'agent_v0.py').read_bytes())
    assert audit['reachable']==audit['total']==1124
    assert not any(audit[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    assert len(audit['comparisons'])==len({r['sha256'] for r in audit['comparisons']})==audit['peers']
    peers=sorted((name,r['sha256']) for r in audit['comparisons'] for name in r['paths'])
    assert len(peers)==audit['paths']
    delta=audit['since_v8']
    assert delta['reference']==ex.o.SHA and not any(delta[k] for k in ('removed','newly_dead','unreachable'))
    if live:
        sys.path.insert(0,str(HERE))
        import compare,gate9
        assert inputs=={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in gate9.inputs()}
        current=sorted((name,digest(raw)) for name,raw in compare.audit.files())
        assert current==peers,(set(current)-set(peers),set(peers)-set(current))
        print('Current peer inputs match',len(peers),flush=True)
    records={s:read(s+'.json') for s in ex.SUITES}
    checks,extra,panel,restored,old=[records[s] for s in ex.SUITES]
    assert checks['sha256']==extra['sha256']==panel['sha256']==restored['sha256']==old['trial']==SHA
    assert old==ex.bound_history()
    assert checks['reference']==ex.o.SHA and checks['plan']=='HJKR'
    assert delta['changed']==read('../v9-plan/comparison.json')['changed']==sorted(checks['entrypoint'])
    assert all(checks['entrypoint'].values()) and len(checks['matched_records'])==37
    stats=read('../v9-plan/summary.json')
    assert checks['summary']==stats['stores'][ex.ARM]
    assert checks['paths']==read('../v9-plan/chains.json')[ex.ARM]
    assert checks['combined']==read('../v9-plan/combined.json')[ex.ARM]
    assert len(extra['stores'])==10 and len(extra['paths'])==7 and len(extra['nested'])==11
    assert len(checks['paths']['chains'])==25 and len(checks['combined'])==3
    assert restored==dict(read('../v8/panel.json'),sha256=SHA) and restored['matched']==8091
    assert panel['matched']==sum(r['n'] for r in panel['summary'].values())==2612
    for driver,r in panel['summary'].items():
        assert all(stats['panel'][driver][ex.ARM]['all'][k]==v for k,v in r.items() if k!='digest')
    assert old['stores']==57 and old['extra']==25
    for n in range(9):
        for suffix in ('py','json'):
            prev=FORK/f'agent_v{n}.{suffix}'
            assert prev.read_bytes()==git(PLAN,prev)
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v9-plan',
                    'forks/fork_5/update-plan-agent-v9-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if source=='agent_v9.py':
        rec=read('../../agent_v9.json')
        assert rec['version']==9 and rec['artifact']==dict(bytes=len(raw),sha256=SHA)
        assert rec['source']==dict(path='forks/fork_5/agent.py',sha256=SHA,same_bytes_as_artifact=True)
        assert (ROOT/rec['version_file']).resolve()==FORK/source
        assert (ROOT/rec['gates']['report']).resolve()==HERE/'gates.json'
        assert all(gate[k]==v for k,v in rec['gates'].items() if k!='report')
        assert rec['status']=='not submitted' and not rec['paid_evaluations'] and not rec['submissions']
        for name in ('agent.py','dist/agent.py'):
            assert git(rec['build_commit'],FORK/name)==raw
        for name in FILES:
            assert git(rec['build_commit'],HERE/name)==(HERE/name).read_bytes(),name
    def replay(suite):
        data=subprocess.check_output([sys.executable,'-IB',str(HERE/'exercise9.py'),suite,'--source',source],cwd=ROOT)
        assert data==(HERE/(suite+'.json')).read_bytes(),suite
        print('Reproduced',suite,flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(replay,('restored','preserved','panel','additional','checks') if full else ('checks','additional')))
    print('Verified',source,len(raw),SHA)

if __name__=='__main__':
    assert __debug__
    arg=argparse.ArgumentParser()
    arg.add_argument('--source',choices=ex.SOURCES,default='agent_v9.py')
    arg.add_argument('--live',action='store_true')
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--workers',type=int,default=2)
    args=arg.parse_args()
    verify(args.source,args.full,args.live,args.workers)
