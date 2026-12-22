"""Reconstruct the four reversible stages of train v118 from the immutable v117 archive."""
from pathlib import Path
import runpy,sys,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
P=A/'v118-plan'
I=runpy.run_path(str(A/'v117-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='940d252555b1a8d006c096ba86ba24e77bfa61db6336894da53b67ed5abc70a6'
PLAN='18a5b880e9fa1e6f67fd5577cb7fcd9504446ec9'
META=dict(sha256=PIN,bytes=899708,room=291)
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for path in (F/'agent_v117.py',F/'agent_v117.json',P/'decision-Codex.json',F/'update-plan-agent-v118-Codex-2026-12-22.md'):
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    decision=read(P/'decision-Codex.json')
    assert decision['control']==I['META'] and decision['candidate']==META
    for name,pin in decision['files'].items():assert sha((P/name).read_bytes())==pin
    source=(F/'agent_v117.py').read_bytes()
    assert sha(source)==BASE and len(source)==899984
    edits=read(J/'patch-Codex.json')
    assert list(edits)==['compact','scope','scoped','narrow']
    trials=runpy.run_path(str(P/'trials-Codex.py'))
    compact=trials['compact'](source.decode())
    control=ast.parse(compact)
    assert read(P/'final/bindings-Codex.json')['programs']['compact']['sha256']==sha(compact.encode())
    affected={'compact':set(),'scope':{'request_scope'},'scoped':{'read_items'},'narrow':{'note_reply'}}
    for label,stage in edits.items():
        rows=source.decode().splitlines(True)
        for pos,before,after in reversed(stage['changes']):
            assert rows[pos-1:pos-1+len(before)]==before
            rows[pos-1:pos-1+len(before)]=after
        updated=''.join(rows).encode()
        for pos,before,after in stage['changes']:
            assert rows[pos-1:pos-1+len(after)]==after
            rows[pos-1:pos-1+len(after)]=before
        assert ''.join(rows).encode()==source and sha(updated)==stage['hash']
        assert len(updated)==stage['size']<900000
        compile(updated,'agent.py','exec')
        assert sha(updated)==read(P/'final/bindings-Codex.json')['programs'][label]['sha256']
        tree=ast.parse(updated)
        altered=ast.parse(updated)
        for key in affected[label]:
            assert ast.dump(method(tree,key))!=ast.dump(method(control,key))
            method(tree,key).body=method(control,key).body
        assert ast.dump(tree)==ast.dump(control)
        control=altered
        source=updated
    assert sha(source)==PIN and len(source)==META['bytes']
    return source
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v118.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
