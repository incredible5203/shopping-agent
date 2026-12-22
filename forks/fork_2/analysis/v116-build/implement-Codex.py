"""Reconstruct the four reversible stages of train v116 from the immutable v115 archive."""
from pathlib import Path
import runpy,sys,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
P=A/'v116-plan'
I=runpy.run_path(str(A/'v115-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='867be569cb8f66d11952b92420e816d74dc5ba63525f9c8980a840135b9a398d'
PLAN='a6d509391f9442075ba57dccd6a17d8781f4f54b'
META=dict(sha256=PIN,bytes=899864,room=135)
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for path in (F/'agent_v115.py',F/'agent_v115.json',P/'decision-Codex.json',F/'update-plan-agent-v116-Codex-2026-12-22.md'):
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    decision=read(P/'decision-Codex.json')
    assert decision['control']==I['META'] and decision['candidate']==META
    for name,pin in decision['files'].items():assert sha((P/name).read_bytes())==pin
    source=(F/'agent_v115.py').read_bytes()
    assert sha(source)==BASE and len(source)==899953
    edits=read(J/'patch-Codex.json')
    assert list(edits)==['compact','indirect','scoped','limited']
    trials=runpy.run_path(str(P/'trials-Codex.py'))
    compact=trials['compact'](source.decode())
    control=ast.parse(compact)
    assert read(P/'decision/bindings-Codex.json')['programs']['compact']['sha256']==sha(compact.encode())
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
        if label=='scoped':
            assert updated==trials['trial'](compact,('cart','order','grant','resumed','indirect')).encode()
        else:assert sha(updated)==read(P/'decision/bindings-Codex.json')['programs'][label]['sha256']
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
        assert not (F/'agent_v116.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
