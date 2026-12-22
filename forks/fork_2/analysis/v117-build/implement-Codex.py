"""Reconstruct the five reversible stages of train v117 from the immutable v116 archive."""
from pathlib import Path
import runpy,sys,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
P=A/'v117-plan'
I=runpy.run_path(str(A/'v116-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='443608483b663620abac522cc8b841aede5de61b841e75874f266094277fe038'
PLAN='86669b0f5f110f7a0626652d2c35aa26aaa51c8d'
META=dict(sha256=PIN,bytes=899984,room=15)
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for path in (F/'agent_v116.py',F/'agent_v116.json',P/'decision-Codex.json',F/'update-plan-agent-v117-Codex-2026-12-22.md'):
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    decision=read(P/'decision-Codex.json')
    assert decision['control']==I['META'] and decision['candidate']==META
    for name,pin in decision['files'].items():assert sha((P/name).read_bytes())==pin
    source=(F/'agent_v116.py').read_bytes()
    assert sha(source)==BASE and len(source)==899864
    edits=read(J/'patch-Codex.json')
    assert list(edits)==['factor', 'compact', 'words', 'both', 'bounded']
    trials=runpy.run_path(str(P/'trials-Codex.py'))
    compact=trials['compact'](trials['factor'](source.decode()))
    control=ast.parse(compact)
    assert read(P/'final/bindings-Codex.json')['programs']['compact']['sha256']==sha(compact.encode())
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
        method(tree,'note_reply').body=method(control,'note_reply').body
        assert ast.dump(tree)==ast.dump(control)
        source=updated
    assert sha(source)==PIN and len(source)==META['bytes']
    return source
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v117.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
