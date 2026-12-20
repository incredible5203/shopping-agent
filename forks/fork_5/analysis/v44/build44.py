"""Build the reviewed bytes using the private fork gates. Preserve the frozen controls."""
from pathlib import Path
import ast, json, sys, subprocess
from unittest.mock import patch
from types import SimpleNamespace
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v43')]
import build43 as prior, tempfile
from build43 import FORK,ROOT,sha,release,normalize,encode,ex,git,gate,audit
Q=HERE.parent/'v44-plan'
S=Q
FINAL='QLRS'
PLAN='dcaed7013c76c6e5612ebfd4a39476156dcde853'
FREEZE='f4dd05b8bfeb401feaebea128ea93f2089773fdf'
SHA='c5fa490a9e9e6ca5d97a281d9ebed4276aa4baa517087b6c7613c6fdcf15958f'
SIZE=899038
SOURCES=('agent.py','dist/agent.py','agent_v44.py')

def read(name):return json.loads((HERE/name).read_bytes())
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=1,sort_keys=True,ensure_ascii=False)+'\n')

def source(name):
    path=FORK/name
    assert name in SOURCES and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)==SIZE<900000 and sha(raw)==SHA
    return raw.decode()

def predecessor():
    original=prior.source('agent_v43.py').encode()
    for path in prior.SOURCES:
        assert git(PLAN,FORK/path)==git(FREEZE,FORK/path)==original
    assert git(FREEZE,FORK/'agent_v43.json')==(FORK/'agent_v43.json').read_bytes()
    rec=prior.read('../../agent_v43.json')
    assert rec['artifact']==dict(bytes=len(original),sha256=prior.SHA) and rec['gates']['ok']
    return dict(build=rec['build_commit'],sha256=prior.SHA,bytes=len(original))

@lru_cache(None)
def planning():
    # Give the pinned generator an isolated v43 checkout for its import checks.
    # Restoring prior.FORK before loading any store drivers keeps their data paths intact.
    assert git(PLAN,Q/'trial44.py')==(Q/'trial44.py').read_bytes()
    sys.path[:0]=[str(HERE),str(Q)]
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        (root/'dist').mkdir()
        old=prior.source('agent_v43.py')
        for path in prior.SOURCES:(root/path).write_text(old)
        with patch.object(prior,'FORK',root):
            import trial44
    assert Path(trial44.__file__)==Q/'trial44.py'
    assert trial44.BASE==old
    return trial44

def approved():
    code=planning().trial(FINAL)
    raw=code.encode()
    assert len(raw)==SIZE and SIZE+89<900000 and sha(raw)==SHA
    return code

def static():
    code=source('agent.py')
    assert code==approved()
    control=predecessor()
    comparison=read('../v44-plan/inherited-QLRS.json')['compare']
    assert control==comparison['control']
    stages={k:dict(bytes=len(s.encode()),sha256=sha(s.encode())) for k in planning().ARMS for s in [planning().trial(k)]}
    assert all(v['bytes']<900000 for v in stages.values())
    assert planning().check()==read('../v44-plan/sizes.json')
    assert stages[FINAL]==dict(bytes=SIZE,sha256=SHA)
    b=gate.b
    b.use_line('fork_5')
    tree=ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    assert not b.new_identity(tree)[0]
    a=ex.load(code)
    allowed=read('allowlist.json')['models']
    models=sorted({a.LIGHT,a.HEAVY,a.SPARE})
    assert set(models)<=set(allowed) and a._Limits().spend_hard==.048855
    def methods(text):
        nodes,used,_=audit.reachable(ast.parse(text))
        assert nodes.keys()==used
        return {k:ast.dump(v) for k,v in nodes.items()}
    old,new=methods(prior.source('agent_v43.py')),methods(code)
    assert len(old)==len(new)==1138 and old.keys()==new.keys()
    changed=sorted(k for k in new if old.get(k)!=new[k])
    assert changed==['Ending.finish', 'Loom.turn_open', 'Request._state', 'Runtime.act', 'Runtime.dispatch_issue', 'Runtime.note_seen']==comparison['changed']
    return dict(plan=PLAN,models=models,available=len(allowed),changed=changed,stages=stages,reachable=len(new))

def run(command):
    assert __debug__ and Path.cwd()==ROOT
    gate.b.use_line('fork_5')
    if command=='implement':
        predecessor()
        original=prior.source('agent_v43.py')
        assert all(prior.source(n)==original for n in prior.SOURCES)
        assert not (FORK/'agent_v44.py').exists()
        raw=approved().encode()
        assert git(PLAN,S/'summary.json')==(S/'summary.json').read_bytes()
        print('Implement',FINAL,len(raw),sha(raw))
        assert not (FORK/'agent_v44.json').exists()
        (FORK/'agent.py').write_bytes(raw)
    elif command=='source':write('source.json',static())
    elif command=='audit':
        source('agent.py')
        report=audit.inspect()
        assert report['sha256']==SHA and report['total']==report['reachable']==1138
        assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
        report['since_v43']=dict(reference=prior.SHA,changed=['Ending.finish', 'Loom.turn_open', 'Request._state', 'Runtime.act', 'Runtime.dispatch_issue', 'Runtime.note_seen'],unreachable=[])
        write('audit.json',report)
        print(report['paths'],report['peers'])
    elif command=='copies':
        inputs=read('gate-inputs.json')
        peers={path:r['sha256'] for r in read('audit.json')['comparisons'] for path in r['paths']}
        copies={}
        for path in gate.inputs():
            key=str(path.relative_to(ROOT))
            if key in inputs and (key in peers or not path.stem.startswith('agent_v')):
                assert sha(path.read_bytes())==inputs[key],key
                continue
            dist=str(Path(key).parent/'dist/agent.py')
            assert (key not in inputs or key not in peers) and path.stem.startswith('agent_v') and path.stem[7:].isdigit()
            raw=path.read_bytes()
            info=json.loads(path.with_suffix('.json').read_bytes())
            assert info['version_file']==key and info['artifact']==dict(bytes=len(raw),sha256=sha(raw))
            assert raw==(ROOT/dist).read_bytes()==git(info['build_commit'],ROOT/dist)
            assert sha(raw)==inputs[dist]==peers[dist]==inputs.get(key,sha(raw))==peers.get(key,sha(raw))
            copies[key]=dict(distribution=dist,sha256=sha(raw),build=info['build_commit'])
        write('peer-copies.json',copies)
        print('Additional numbered copies',sorted(copies))
    elif command=='gates':
        code=source('agent.py')
        assert git('HEAD',FORK/'agent.py')==code.encode()
        dist=gate.b.DIST
        assert not dist.is_symlink() and sha(dist.read_bytes()) in (SHA,prior.SHA)
        dist.write_bytes(code.encode())
        with patch.object(gate,'HERE',HERE):gate.build()
        assert source('dist/agent.py')==code
    else:
        assert command=='freeze'
        import runpy
        check=runpy.run_path(str(HERE/'verify.py'))['verify']
        # Keep the checked build inventory reproducible when other lines advance.
        check('dist/agent.py',live=True)
        for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.glob('*')]:
            if path.is_file():assert git('HEAD',path)==path.read_bytes()
        args=SimpleNamespace(version=44,label='Respect delivered question and contact stops and hold purchases with unresolved shopper requirements',
                             json=(HERE/'gates.json').relative_to(ROOT))
        gate.b.freeze(read('gates.json'),args)
        assert source('agent_v44.py')==source('agent.py')

if __name__=='__main__':run(sys.argv[1])
