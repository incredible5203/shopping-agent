"""Install only the frozen v77 successor selected by the v78 review."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v78-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='58b0617077ec7dd70febec4d4cb9b8c919347629'
PIN='832aca56b61966dcc0ce22627e4f11b8967a3af12436a02d30183b098971be81'
def build():
    raw=T['build']('signal').encode()
    assert len(raw)==899883<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v77.py'),str(F/'agent_v77.json'),
        str(F/'update-plan-agent-v78-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==29 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'work'
    report=read(P/'audit-Codex.json')
    assert report['selected']=='signal' and read(q/'layout.json')==report['layout']==T['proof']()
    for arm in ('v77','layout','reuse','stop','signal'):
        b=T['build'](arm).encode()
        assert len(b)<900000 and b==(q/'arms'/(arm+'.py')).read_bytes()
        assert report['sources'][arm]==read(q/'sources.json')['trials'][arm]==dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
    # Reverse only the shared expression, two history tests and the consumer.
    ref=ast.parse(T['build']('layout'))
    tree=ast.parse(raw)
    def get(t,kind,ln):
        v,=[n for n in ast.walk(t) if isinstance(n,kind) and n.lineno==ln]
        return v
    def same(a,b):assert ast.dump(a)==ast.dump(b)
    assign=get(tree,ast.Assign,8309)
    assert [n.id for n in assign.targets[0].elts]==['delivery','inscription']
    inscription=assign.value.elts[1]
    assign.targets=[assign.targets[0].elts[0]]
    assign.value=assign.value.elts[0]
    call=get(tree,ast.Assign,8314).value.values[-1]
    assert call.args[0].id=='inscription'
    call.args[0]=inscription
    generator,=[n for n in ast.walk(get(tree,ast.If,8331).test)if isinstance(n,ast.GeneratorExp)]
    assert generator.elt.values.pop().args[0].id=='inscription'
    cond=get(tree,ast.If,8517)
    choice,=[n for n in cond.test.values if isinstance(n,ast.BoolOp) and isinstance(n.values[0],ast.Name)and n.values[0].id=='ordinary']
    assert isinstance(choice.op,ast.Or) and choice.values[1].func.id=='all'
    cond.test.values[cond.test.values.index(choice)]=choice.values[0]
    branch,=cond.body
    same(branch.test,ast.parse('not ordinary',mode='eval').body)
    same(branch.body[0],ast.parse('self.delivery_turn=self.msg_used').body[0])
    cond.body=branch.orelse
    extra=get(tree,ast.If,13282).test.values.pop(1)
    same(extra,ast.parse("getattr(self,'delivery_turn',-1)==self.msg_used",mode='eval').body)
    same(tree,ref)
    return raw
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v77.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
