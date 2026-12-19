"""Build the reviewed bytes using the private fork gates. Preserve the frozen controls."""
from pathlib import Path
import ast, json, sys, subprocess
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v33-plan')]
import trial33 as t, verify33 as decision, build32 as prior, variants33
from build32 import FORK,ROOT,sha,release,normalize,encode,ex,git,gate,audit
from verify33 import FINAL
PLAN='c222fe1b36feb35c04d8d26d4dfd6f03daad0c8c'
FREEZE='c80a4089bae7571e67dda042f875fe7cf05a4d7d'
SHA='dfae9df35329a6f8933ba6f58ca770657239b3b94cbc7fd25f274435d73ca7a1'
SIZE=899872
SOURCES=('agent.py','dist/agent.py','agent_v33.py')

def read(name):return json.loads((HERE/name).read_bytes())
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=1,sort_keys=True,ensure_ascii=False)+'\n')

def source(name):
    path=FORK/name
    assert name in SOURCES and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)==SIZE<900000 and sha(raw)==SHA
    return raw.decode()

def predecessor():
    original=prior.source('agent_v32.py').encode()
    for path in prior.SOURCES:
        assert git(PLAN,FORK/path)==git(FREEZE,FORK/path)==original
    assert git(FREEZE,FORK/'agent_v32.json')==(FORK/'agent_v32.json').read_bytes()
    rec=prior.read('../../agent_v32.json')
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
    layout,stats=t.layout(prior.source('agent_v32.py'))
    assert stats==summary['release']['layout']
    with patch.object(variants33,'room',lambda:layout):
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
    old,new=methods(prior.source('agent_v32.py')),methods(code)
    assert len(old)==1133 and len(new)==1134 and old.keys()<new.keys()
    assert new.keys()-old.keys()=={'CartGate.property_conflict'}
    changed=sorted(k for k in new if old.get(k)!=new[k])
    assert changed==decision.saved('compare')['changed']
    assert set(changed)==set().union(*(row['events'] for row in decision.saved('paths33').values()))
    return dict(plan=PLAN,models=models,available=len(allowed),changed=changed,stages=stages,reachable=len(new))

def run(command):
    assert __debug__ and Path.cwd()==ROOT
    gate.b.use_line('fork_5')
    if command=='implement':
        predecessor()
        original=prior.source('agent_v32.py')
        assert all(prior.source(n)==original for n in prior.SOURCES)
        assert not (FORK/'agent_v33.py').exists()
        assert decision.manifest()==t.read('summary.json')['inputs']
        raw=t.variant(FINAL).encode()
        assert sha(raw)==SHA and len(raw)==SIZE
        (FORK/'agent.py').write_bytes(raw)
    elif command=='source':write('source.json',static())
    elif command=='audit':
        source('agent.py')
        report=audit.inspect()
        assert report['sha256']==SHA and report['total']==report['reachable']==1134
        assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
        report['since_v32']=dict(reference=prior.SHA,changed=decision.saved('compare')['changed'],unreachable=[])
        write('audit.json',report)
        print(report['paths'],report['peers'])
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
        check('dist/agent.py')
        for path in [FORK/'agent.py',FORK/'dist/agent.py',*HERE.glob('*')]:
            if path.is_file():assert git('HEAD',path)==path.read_bytes()
        args=SimpleNamespace(version=33,label='Check exact properties before cart edits and approval, preserve context and report contested read prices',
                             json=(HERE/'gates.json').relative_to(ROOT))
        gate.b.freeze(read('gates.json'),args)
        assert source('agent_v33.py')==source('agent.py')

if __name__=='__main__':run(sys.argv[1])
