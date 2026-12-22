"""Reconstruct the five reversible stages of train v114 from the immutable v113 archive."""
from pathlib import Path
import runpy,sys,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
P=A/'v114-plan'
I=runpy.run_path(str(A/'v113-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='218068d8124f95fe1c5d79a0b8bc5c8982dd50353f118f532d207af77f9c49d8'
PLAN='933ab89e2a58e56c6a65e67d836e6831cb724ed6'
META=dict(sha256=PIN,bytes=899843,room=156)
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for path in (F/'agent_v113.py',F/'agent_v113.json',P/'decision-Codex.json',F/'update-plan-agent-v114-Codex-2026-12-22.md'):
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    decision=read(P/'decision-Codex.json')
    assert decision['control']==I['META'] and decision['candidate']==META
    for name,pin in decision['files'].items():assert sha((P/name).read_bytes())==pin
    source=(F/'agent_v113.py').read_bytes()
    assert sha(source)==BASE and len(source)==899996
    edits=read(J/'patch-Codex.json')
    assert list(edits)==['compact','factored','waiver','report','literal']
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
        if label in ('compact','factored'):
            assert sha(updated)==read(P/'bindings-Codex.json')['programs'][label]['sha256']
        if label=='factored':control=ast.parse(updated)
        if label in ('waiver','report','literal'):
            tree=ast.parse(updated)
            method(tree,'note_reply').body=method(control,'note_reply').body
            assert ast.dump(tree)==ast.dump(control)
        source=updated
    assert sha(source)==PIN and len(source)==META['bytes']
    return source
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v114.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
