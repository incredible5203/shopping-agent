"""Build the reviewed bytes using the private fork gates. Preserve the frozen controls."""
from pathlib import Path
import ast, json, sys, subprocess
from unittest.mock import patch
from types import SimpleNamespace
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v38')]
import build38 as prior, tempfile, importlib.util
from build38 import FORK,ROOT,sha,release,normalize,encode,ex,git,gate,audit
Q=HERE.parent/'v39-plan'
S=Q/'after-v38'
FINAL='K'
PLAN='6693bb2855e6463dae77a71622858c8979821efd'
FREEZE='56ed7ba29729ffaeca8cde7194b060c5f2019e82'
SHA='c686c0e284d5e6ec22e0ad8b3a20d17622787b5041439a7946d5f1609f5bf152'
SIZE=899891
SOURCES=('agent.py','dist/agent.py','agent_v39.py')

def read(name):return json.loads((HERE/name).read_bytes())
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=1,sort_keys=True,ensure_ascii=False)+'\n')

def source(name):
    path=FORK/name
    assert name in SOURCES and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)==SIZE<900000 and sha(raw)==SHA
    return raw.decode()

def predecessor():
    original=prior.source('agent_v38.py').encode()
    for path in prior.SOURCES:
        assert git(PLAN,FORK/path)==git(FREEZE,FORK/path)==original
    assert git(FREEZE,FORK/'agent_v38.json')==(FORK/'agent_v38.json').read_bytes()
    rec=prior.read('../../agent_v38.json')
    assert rec['artifact']==dict(bytes=len(original),sha256=prior.SHA) and rec['gates']['ok']
    return dict(build=rec['build_commit'],sha256=prior.SHA,bytes=len(original))

@lru_cache(None)
def planning():
    # The original generator checks all three v38 files at import. Give it
    # a private snapshot with the true predecessor at all three paths.
    if 'variants39' not in sys.modules:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            q=root/'analysis/v39-plan'
            q.mkdir(parents=True)
            (root/'dist').mkdir()
            for path in prior.SOURCES:
                (root/path).write_text(prior.source('agent_v38.py'))
            generator=q/'variants39.py'
            generator.write_bytes(git(PLAN,Q/'variants39.py'))
            spec=importlib.util.spec_from_file_location('variants39',generator)
            module=importlib.util.module_from_spec(spec)
            sys.modules['variants39']=module
            spec.loader.exec_module(module)
            module.OUT,module.F,module.A=Q,FORK,FORK/'agent_v38.py'
    sys.path[:0]=[str(S),str(Q)]
    import bounded
    assert (S/'bounded.py').read_bytes()==git(PLAN,S/'bounded.py')
    assert bounded.base.BASE==prior.source('agent_v38.py')
    return bounded

def approved():
    code=planning().trial(FINAL)
    raw=code.encode()
    assert len(raw)==SIZE and SIZE+89<900000 and sha(raw)==SHA
    return code

def static():
    code=source('agent.py')
    assert code==approved()
    control=predecessor()
    comparison=read('../v39-plan/after-v38/inherited-K.json')['compare']
    assert control==comparison['control']
    stages={k:dict(bytes=len(s.encode()),sha256=sha(s.encode())) for k in ('B','X','T','U','W','K') for s in [planning().trial(k)]}
    assert all(v['bytes']<900000 for v in stages.values())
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
    old,new=methods(prior.source('agent_v38.py')),methods(code)
    assert len(old)==len(new)==1138 and old.keys()==new.keys()
    changed=sorted(k for k in new if old.get(k)!=new[k])
    assert changed==['Interview.next_question']==comparison['changed']
    return dict(plan=PLAN,models=models,available=len(allowed),changed=changed,stages=stages,reachable=len(new))

def run(command):
    assert __debug__ and Path.cwd()==ROOT
    gate.b.use_line('fork_5')
    if command=='implement':
        predecessor()
        original=prior.source('agent_v38.py')
        assert all(prior.source(n)==original for n in prior.SOURCES)
        assert not (FORK/'agent_v39.py').exists()
        raw=approved().encode()
        assert git(PLAN,S/'summary.json')==(S/'summary.json').read_bytes()
        print('Implement',FINAL,len(raw),sha(raw))
        assert not (FORK/'agent_v39.json').exists()
        (FORK/'agent.py').write_bytes(raw)
    elif command=='source':write('source.json',static())
    elif command=='audit':
        source('agent.py')
        report=audit.inspect()
        assert report['sha256']==SHA and report['total']==report['reachable']==1138
        assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
        report['since_v38']=dict(reference=prior.SHA,changed=['Interview.next_question'],unreachable=[])
        write('audit.json',report)
        print(report['paths'],report['peers'])
    elif command=='copies':
        inputs=read('gate-inputs.json')
        peers={path:r['sha256'] for r in read('audit.json')['comparisons'] for path in r['paths']}
        copies={}
        for path in gate.inputs():
            key=str(path.relative_to(ROOT))
            if key in inputs:
                assert sha(path.read_bytes())==inputs[key],key
                continue
            dist=str(Path(key).parent/'dist/agent.py')
            assert key not in peers and path.stem.startswith('agent_v') and path.stem[7:].isdigit()
            raw=path.read_bytes()
            info=json.loads(path.with_suffix('.json').read_bytes())
            assert info['version_file']==key and info['artifact']==dict(bytes=len(raw),sha256=sha(raw))
            assert raw==(ROOT/dist).read_bytes()==git(info['build_commit'],ROOT/dist)
            assert sha(raw)==inputs[dist]==peers[dist]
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
        args=SimpleNamespace(version=39,label='Focus a single available contact on one explicitly requested property while preserving compound questions',
                             json=(HERE/'gates.json').relative_to(ROOT))
        gate.b.freeze(read('gates.json'),args)
        assert source('agent_v39.py')==source('agent.py')

if __name__=='__main__':run(sys.argv[1])
