"""Build the reviewed bytes using the private fork gates. Preserve the frozen controls."""
from pathlib import Path
import ast, json, sys, subprocess
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v27-plan')]
import trial27 as t, verify27 as decision, build26 as prior, variants27
from build26 import FORK,ROOT,sha,release,normalize,encode,ex,git,gate,audit
from verify27 import FINAL
PLAN='b62dce2bb6f6b0ed05559764bb5468bcbb6d3afc'
FREEZE='521e71984c77c487e6bdbf283db9b218911ccafb'
SHA='3a253997e154c718ed15b098874ccb9fb2b2a92084e77ddad288367f014389f1'
SIZE=899264
SOURCES=('agent.py','dist/agent.py','agent_v27.py')

def read(name):return json.loads((HERE/name).read_bytes())
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=1,sort_keys=True,ensure_ascii=False)+'\n')

def source(name):
    path=FORK/name
    assert name in SOURCES and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)==SIZE<900000 and sha(raw)==SHA
    return raw.decode()

def predecessor():
    original=prior.source('agent_v26.py').encode()
    for path in prior.SOURCES:
        assert git(PLAN,FORK/path)==git(FREEZE,FORK/path)==original
    assert git(FREEZE,FORK/'agent_v26.json')==(FORK/'agent_v26.json').read_bytes()
    rec=prior.read('../../agent_v26.json')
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
    layout,stats=t.layout(prior.source('agent_v26.py'))
    assert stats==summary['release']['layout']
    with patch.object(variants27,'room',lambda:layout):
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
    old,new=methods(prior.source('agent_v26.py')),methods(code)
    assert len(old)==len(new)==1133 and old.keys()==new.keys()
    changed=sorted(k for k in new if old.get(k)!=new[k])
    assert changed==decision.saved('compare')['changed']
    assert set(changed)==set().union(*(row['events'] for row in decision.saved('paths27').values()))
    return dict(plan=PLAN,models=models,available=len(allowed),changed=changed,stages=stages,reachable=len(new))

def run(command):
    assert __debug__ and Path.cwd()==ROOT
    gate.b.use_line('fork_5')
    if command=='source':write('source.json',static())
    elif command=='audit':
        source('agent.py')
        report=audit.inspect()
        assert report['sha256']==SHA and report['total']==report['reachable']==1133
        assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
        report['since_v26']=dict(reference=prior.SHA,changed=decision.saved('compare')['changed'],unreachable=[])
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
        args=SimpleNamespace(version=27,label='Verify short searches and page duties, defer speculative edits and check availability and comparable replacement prices',
                             json=(HERE/'gates.json').relative_to(ROOT))
        gate.b.freeze(read('gates.json'),args)
        assert source('agent_v27.py')==source('agent.py')

if __name__=='__main__':run(sys.argv[1])
