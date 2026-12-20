"""Install only the checked v76 candidate. Protect both the planned evidence and the previous freeze."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,subprocess,json,ast
E=Path(__file__).parent
M=E.parent/'v76-plan'
F=Path('forks/fork_2')
V=runpy.run_path(str(M/'verify-Codex.py'))
R=runpy.run_path(str(E/'trials-Codex.py'))
PIN='8a639c26a8d89ada45e06c0f5ea3f04386ff996d34bdd3ae303a18f94d76e810'
PLAN='044370dc2710a444b00fd5c0d3e84a56a4c314c2'
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
def build():
    raw=R['build']().encode()
    assert len(raw)==899998<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    paths=git('ls-tree','-r',PLAN,'--',str(M),str(F/'agent_v75.py'),str(F/'agent_v75.json'),
        str(F/'update-plan-agent-v76-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==23
    assert git('hash-object','--',*[row.split('\t')[1] for row in paths]).decode().splitlines()==[row.split()[2]for row in paths]
    raw=build()
    q=root/'work'
    assert all(raw==(q/p).read_bytes() for p in ['arms/directrule.py','direct/arms/directrule.py','direct/arms/k.py'])
    assert (q/'arms/k.py').read_bytes()==R['build']('k').encode()
    original=R['base']
    lines={i for i,(l,r)in enumerate(zip(original.splitlines(),raw.decode().splitlines(),strict=True),1)if l!=r}
    audit=V['read'](M/'audit-Codex.json')
    assert V['sources'](q)['sources']==audit['sources']
    assert lines==set(map(int,audit['layout']['sites']))|{8716}
    ref=ast.parse(original)
    candidate=ast.parse(raw)
    node,=[n for n in ast.walk(candidate)if isinstance(n,ast.If)and n.lineno==8716]
    assert node.body[0].targets[0].attr=='bill_grant'
    veto,=[x for x in node.test.values if isinstance(x,ast.UnaryOp)and isinstance(x.op,ast.Not)and isinstance(x.operand,ast.BoolOp)]
    added=veto.operand.values.pop()
    assert added.func.attr=='search'and added.args[1].attr=='request' and added.args[0].left.right.id=='instruction'
    assert ast.dump(candidate)==ast.dump(ref)
    return raw
if __name__=='__main__':
    raw=validate(Path(sys.argv[1]))
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==R['base'].encode()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
