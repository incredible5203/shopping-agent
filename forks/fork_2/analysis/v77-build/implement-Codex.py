"""Install the checked correction to the v77 decision, retaining the exact frozen control."""
from pathlib import Path
from hashlib import sha256
import subprocess,sys,runpy,json,ast
H=Path(__file__).parent
P=H.parent/'v77-plan'
F=Path('forks/fork_2')
assert F.resolve()==P.parent.parent.resolve()
V=runpy.run_path(str(P/'verify-Codex.py'))
R=runpy.run_path(str(H/'trials-Codex.py'))
read=V['read']
PLAN='7751290245b73704bc159089564e6973cfe90726'
PIN='1ff4b90025c364d40ec000ca5f168c2d3451b545beb924b45920e7414bacb7b4'
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
def build():
    raw=R['build']('plain').encode()
    assert len(raw)==899957<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v76.py'),str(F/'agent_v76.json'),
        str(F/'update-plan-agent-v77-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==28 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'work'
    meta=read(q/'sources.json')['trials']
    for name in ('answered','plain','marker','v76'):
        data=R['build'](name).encode()
        assert len(data)<900000 and data==(q/'arms'/(name+'.py')).read_bytes()
        assert meta[name]==dict(bytes=len(data),sha256=sha256(data).hexdigest(),room=899999-len(data))
    assert meta['answered']==read(P/'audit-Codex.json')['sources']['answered']
    assert read(q/'layout.json')==read(P/'audit-Codex.json')['layout']
    assert sha256((F/'agent_v76.py').read_bytes()).hexdigest()==R['V']['pin']
    prior=R['build']('answered')
    assert [i for i,(l,r) in enumerate(zip(prior.splitlines(),raw.decode().splitlines(),strict=True),1)if l!=r]==[8716,8980]
    # The only added tests narrow the whitespace comparison and the new second-writer veto.
    old,now=map(ast.parse,(prior,raw))
    def take(tree,kind,line):
        v,=[node for node in ast.walk(tree)if isinstance(node,kind) and node.lineno==line]
        return v
    x=take(now,ast.IfExp,8716)
    assert isinstance(x.test,ast.NamedExpr) and x.test.target.id=='plain'
    assert isinstance(x.test.value.op,ast.And) and len(x.test.value.values)==2
    x.test=x.test.value.values[0]
    flag=take(now,ast.Assign,8980).value.elts[1].values[-1].operand
    assert isinstance(flag.op,ast.And)and flag.values.pop(1).id=='plain'
    assert ast.dump(now)==ast.dump(old)
    return raw
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v76.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
