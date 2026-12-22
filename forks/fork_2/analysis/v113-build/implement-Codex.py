"""Apply four reversible stages to the immutable train v112 archive."""
from pathlib import Path
import runpy,sys,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
P=A/'v113-plan'
I=runpy.run_path(str(A/'v112-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='eea1d9a86adfc1dc415c4e09c813b9780918f9272fc17c27900f74eef502e0f7'
PLAN='f7f83b7d129e85936a1957e96ef34227fa57bba8'
META=dict(sha256=PIN,bytes=899996,room=3)
steps={'compact':'0f3c6ae83c5bcaa57596a84b733de40981414da670f59c6d397a58c502566332',
       'permission':'66483f3480a61b4f78e18d2a0b710f44162d7647a95b238388c2889bd2f3db30',
       'read':'71b7828355f4031f2c1d5dd96a8bbb7f944f0e2cc83881a519694c4444395187','quote':PIN}
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for path in (F/'agent_v112.py',F/'agent_v112.json',P/'decision-Codex.json',F/'update-plan-agent-v113-Codex-2026-12-22.md'):
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    decision=read(P/'decision-Codex.json')
    assert decision['control']==I['META'] and decision['selected']=='decision/selected' and decision['candidate']==META
    for name,pin in decision['files'].items():assert sha((P/name).read_bytes())==pin
    source=(F/'agent_v112.py').read_bytes()
    assert sha(source)==BASE and len(source)==899667
    edits=read(J/'patch-Codex.json')
    assert list(edits)==list(steps)
    for label,stage in edits.items():
        rows=source.decode().splitlines(True)
        for pos,before,after in reversed(stage):
            assert rows[pos-1:pos-1+len(before)]==before
            rows[pos-1:pos-1+len(before)]=after
        updated=''.join(rows).encode()
        for pos,before,after in stage:
            assert rows[pos-1:pos-1+len(after)]==after
            rows[pos-1:pos-1+len(after)]=before
        assert ''.join(rows).encode()==source and sha(updated)==steps[label]
        compile(updated,'agent.py','exec')
        if label=='compact':
            compact=ast.parse(updated)
            names={'NOPAY':'Payment refused','HALT':'Shopping cancelled','WITHHELD':'Payment withheld','UNPROVEN':'Conditional payment not verified'}
            class Undo(ast.NodeTransformer):
                def visit_Name(self,n):
                    return ast.Constant(names[n.id])if n.id in names else n
            probe=ast.parse(updated)
            defs={n.targets[0].id:n for n in probe.body if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id in names}
            assert {k:n.value.value for k,n in defs.items()}==names
            for node in defs.values():probe.body.remove(node)
            assert ast.dump(Undo().visit(probe))==ast.dump(ast.parse(source))
        source=updated
    tree=ast.parse(source)
    for name in ('act','buy_holds','purchase_hold','quote_lines'):
        new,old=method(tree,name),method(compact,name)
        new.body=old.body
        if name=='quote_lines':new.args=old.args
    assert ast.dump(tree)==ast.dump(compact)
    assert len(source)==META['bytes']<900000
    return source
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v113.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
