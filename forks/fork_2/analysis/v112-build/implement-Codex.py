"""Replay the four reviewed changes on numbered v111 with exact preimages and reverse checks."""
from pathlib import Path
import runpy,sys,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
P=A/'v112-plan'
I=runpy.run_path(str(A/'v111-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='f7d0fe75a941c4c773f3e1e5e16bfb79b1d5839c077f362bd7db6e3d60921265'
PLAN='feeb4aa1b1710b519bfc40cb649b6be08c4e0d24'
META=dict(sha256=PIN,bytes=899667,room=332)
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    for f in (F/'agent_v111.py',F/'agent_v111.json',P/'decision-Codex.json',F/'update-plan-agent-v112-Codex-2026-12-22.md'):
        assert f.read_bytes()==git('show',PLAN+':'+str(f))
    decision=read(P/'decision-Codex.json')
    assert decision['control']==I['META'] and decision['selected']=='selected' and decision['candidate']==META
    for name,pin in decision['files'].items():assert sha((P/name).read_bytes())==pin
    meta=read(P/'bindings-Codex.json')['programs']
    source=(F/'agent_v111.py').read_bytes()
    assert sha(source)==BASE and len(source)==899972
    steps=read(J/'patch-Codex.json')
    assert list(steps)==['compact','scale','metric','selected']
    for label,edits in steps.items():
        rows=source.decode().splitlines(True)
        for pos,before,after in reversed(edits):
            assert rows[pos-1:pos-1+len(before)]==before
            rows[pos-1:pos-1+len(before)]=after
        updated=''.join(rows).encode()
        for pos,before,after in edits:
            assert rows[pos-1:pos-1+len(after)]==after
            rows[pos-1:pos-1+len(after)]=before
        assert ''.join(rows).encode()==source
        compile(updated,'agent.py','exec')
        assert meta[label]==dict(bytes=len(updated),room=899999-len(updated),sha256=sha(updated))
        if label=='compact':
            recipe=runpy.run_path(str(P/'trials-Codex.py'))
            assert recipe['compact'](source.decode()).encode()==updated
            compact=ast.parse(updated)
        source=updated
    tree=ast.parse(source)
    for name in ('read_items','need_stated','absorb'):
        method(tree,name).body=method(compact,name).body
    assert ast.dump(tree)==ast.dump(compact)
    assert meta['selected']==META and len(source)<900000
    return source
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v112.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
