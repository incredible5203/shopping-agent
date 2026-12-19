"""Build the reviewed bytes using the private fork gates. Preserve the frozen controls."""
from pathlib import Path
import ast, json, sys, subprocess
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v20-plan')]
import core20 as c, trial20 as t, trace20 as trace, verify20 as decision
from core20 import FORK,ROOT,sha,release,normalize,encode,ex
from trace20 import FINAL
PLAN='3d97a69656af8bdd1c75a1b279f96a3c81c41dce'
SHA='7c1d03563733da412fee6e7d46b5b5556751b982de35bcd2534dbeaeaae7bf5e'
SIZE=899676
SOURCES=('agent.py','dist/agent.py','agent_v20.py')
audit,gate=release.audit,release.gate9
git=release.git

def read(name):return json.loads((HERE/name).read_bytes())
def write(name,d):(HERE/name).write_text(json.dumps(d,indent=1,sort_keys=True,ensure_ascii=False)+'\n')

def source(name):
    path=FORK/name
    assert name in SOURCES and not path.is_symlink()
    raw=path.read_bytes()
    assert len(raw)==SIZE<900000 and sha(raw)==SHA
    return raw.decode()

def predecessor():
    assert sha(c.SOURCE)==c.SHA and len(c.SOURCE)==899909
    for name in release.SOURCES:
        assert git(PLAN,FORK/name)==git(c.FREEZE,FORK/name)==c.SOURCE
    assert git(c.FREEZE,FORK/'agent_v19.json')==(FORK/'agent_v19.json').read_bytes()
    assert read('../../agent_v19.json')['build_commit']==c.BUILD
    control=dict(freeze=c.FREEZE,build=c.BUILD,sha256=c.SHA,bytes=len(c.SOURCE),
                 paid=sha((HERE.parent/'v10-paid/evidence.json.xz').read_bytes()))
    assert control==t.get(FINAL,'compare')['control']
    return control

def static():
    code=source('agent.py')
    assert code==t.variant(FINAL)
    summary=c.read('summary.json')
    assert decision.manifest()==summary['inputs']
    assert predecessor()==summary['verification']['control']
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
    old,new=methods(c.SOURCE),methods(code)
    assert len(new)==1131 and new.keys()-old.keys()=={'CartFit.answer_fit'} and old.keys()<=new.keys()
    changed=sorted(k for k in new if old.get(k)!=new[k])
    assert changed==t.get(FINAL,'compare')['changed']
    stages=summary['verification']['stages']
    assert all(t.identity(k)==v for k,v in stages.items()) and stages[FINAL]==dict(bytes=SIZE,sha256=SHA)
    return dict(plan=PLAN,models=models,available=len(allowed),changed=changed,stages=stages,reachable=len(new))

def run(command):
    assert __debug__ and Path.cwd()==ROOT
    gate.b.use_line('fork_5')
    if command=='source':write('source.json',static())
    elif command=='audit':
        source('agent.py')
        report=audit.inspect()
        assert report['sha256']==SHA and report['total']==report['reachable']==1131
        assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
        report['since_v19']=dict(reference=c.SHA,changed=t.get(FINAL,'compare')['changed'],unreachable=[])
        write('audit.json',report)
        print(report['paths'],report['peers'])
    elif command=='gates':
        code=source('agent.py')
        assert git('HEAD',FORK/'agent.py')==code.encode()
        dist=gate.b.DIST
        assert not dist.is_symlink() and sha(dist.read_bytes()) in (SHA,c.SHA)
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
        args=SimpleNamespace(version=20,label='Bind customer answers to products, preserve named pairs and recheck offers and read costs',
                             json=(HERE/'gates.json').relative_to(ROOT))
        gate.b.freeze(read('gates.json'),args)
        assert source('agent_v20.py')==source('agent.py')

if __name__=='__main__':run(sys.argv[1])
