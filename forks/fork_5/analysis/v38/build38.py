"""Build the reviewed bytes using the private fork gates. Preserve the frozen controls."""
from pathlib import Path
import ast, json, sys, subprocess
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v38-plan')]
import trial38 as t, verify38 as decision, build37 as prior, variants38
from build37 import FORK,ROOT,sha,release,normalize,encode,ex,git,gate,audit
from verify38 import FINAL
PLAN='920614e892f7baa3e0dd4cec5d5a37849309db73'
FREEZE='b5844e3ce6248f0d0cff0a1c505a1d5a3551df0d'
SHA='529b4b2b1bde68e8a822f525475ec12f1f45cbcaf70f41898facc6245b883cb6'
SIZE=899906
SOURCES=('agent.py','dist/agent.py','agent_v38.py')

def read(name):return json.loads((HERE/name).read_bytes())
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=1,sort_keys=True,ensure_ascii=False)+'\n')

def source(name):
    path=FORK/name
    assert name in SOURCES and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)==SIZE<900000 and sha(raw)==SHA
    return raw.decode()

def predecessor():
    original=prior.source('agent_v37.py').encode()
    for path in prior.SOURCES:
        assert git(PLAN,FORK/path)==git(FREEZE,FORK/path)==original
    assert git(FREEZE,FORK/'agent_v37.json')==(FORK/'agent_v37.json').read_bytes()
    rec=prior.read('../../agent_v37.json')
    assert rec['artifact']==dict(bytes=len(original),sha256=prior.SHA) and rec['gates']['ok']
    return dict(build=rec['build_commit'],sha256=prior.SHA,bytes=len(original))

def static():
    code=source('agent.py')
    summary=t.read('summary.json')
    assert decision.manifest()==summary['inputs']
    control=predecessor()
    assert control==summary['release']['control']==decision.saved('compare')['control']
    assert summary['release']['freeze']==FREEZE
    stages=summary['release']['stages']
    layout,stats=t.layout(prior.source('agent_v37.py'))
    assert stats==summary['release']['layout']
    with patch.object(variants38,'room',lambda:layout):
        assert code==t.variant(FINAL)
        assert all(t.identity(k)==v for k,v in stages.items()) and stages[FINAL]==dict(bytes=SIZE,sha256=SHA)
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
    old,new=methods(prior.source('agent_v37.py')),methods(code)
    assert len(old)==len(new)==1138 and old.keys()==new.keys()
    changed=sorted(k for k in new if old.get(k)!=new[k])
    assert changed==decision.saved('compare')['changed']==['CartGate.property_conflict']
    assert set(changed)==set().union(*(row['events'] for row in decision.saved('paths38').values()))
    return dict(plan=PLAN,models=models,available=len(allowed),changed=changed,stages=stages,reachable=len(new))

def run(command):
    assert __debug__ and Path.cwd()==ROOT
    gate.b.use_line('fork_5')
    if command=='implement':
        predecessor()
        original=prior.source('agent_v37.py')
        assert all(prior.source(n)==original for n in prior.SOURCES)
        assert not (FORK/'agent_v38.py').exists()
        assert decision.manifest()==t.read('summary.json')['inputs']
        raw=t.variant(FINAL).encode()
        assert len(raw)==SIZE<900000 and sha(raw)==SHA
        summary=t.read('summary.json')['release']
        assert t.layout(original)[1]==summary['layout']
        for stage,record in summary['stages'].items():
            assert t.identity(stage)==record and record['bytes']<900000
            print(stage,record)
        assert not (FORK/'agent_v38.json').exists()
        (FORK/'agent.py').write_bytes(raw)
    elif command=='source':write('source.json',static())
    elif command=='audit':
        source('agent.py')
        report=audit.inspect()
        assert report['sha256']==SHA and report['total']==report['reachable']==1138
        assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
        report['since_v37']=dict(reference=prior.SHA,changed=decision.saved('compare')['changed'],unreachable=[])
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
        args=SimpleNamespace(version=38,label='Check zero stock before details, recognize multiword sole sellers and verify cheaper eligible alternatives',
                             json=(HERE/'gates.json').relative_to(ROOT))
        gate.b.freeze(read('gates.json'),args)
        assert source('agent_v38.py')==source('agent.py')

if __name__=='__main__':run(sys.argv[1])
