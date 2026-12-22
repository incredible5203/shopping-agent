"""Recreate the reviewed v111 program from the numbered v110 bytes and seven checked edits."""
from pathlib import Path
import ast,sys,runpy
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v110-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[n] for n in ('read','git','sha','PIN','method')]
PIN='b3c0c91711b62d331cc4fcda164b80002a643b60511efcb70a060b647209fac3'
PLAN='4ed615d02a29a1a3c0cadcbd81a8d6d09e684cc6'
META=dict(sha256=PIN,bytes=899972,room=27)
def build():
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    p=A/'v111-plan'
    for f in (F/'agent_v110.py',F/'agent_v110.json',F/'update-plan-agent-v111-Codex-2026-12-22.md',p/'decision-Codex.json',p/'race61/manifest-Codex.json'):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    for name,h in read(p/'race61/manifest-Codex.json').items():
        assert sha((p/'race61'/name).read_bytes())==h
    base=(F/'agent_v110.py').read_bytes()
    assert sha(base)==BASE and len(base)==899689
    spec=read(J/'edits-Codex.json')
    names=spec['names']
    rows=base.splitlines(True)
    tree=ast.parse(base)
    scope=method(tree,'note_reply')
    uses=[v for v in ast.walk(scope) if isinstance(v,ast.Name)]
    assert len(set(names.values()))==len(names)==52
    assert set(names)<={n.id for n in uses if isinstance(n.ctx,ast.Store)}
    assert not set(names.values())&({n.id for n in uses}|{n.arg for n in ast.walk(scope)if isinstance(n,ast.arg)})
    for i,a,z,k in sorted(((v.lineno-1,v.col_offset,v.end_col_offset,v.id)for v in uses if v.id in names),reverse=True):
        assert rows[i][a:z]==k.encode()
        rows[i]=rows[i][:a]+names[k].encode()+rows[i][z:]
    compact=b''.join(rows)
    assert sha(compact)=='5fba884cd0338ba0cda8c0207cb83068ad7800790e0e15bb1ed433142131b914'
    check=ast.parse(compact)
    back={v:k for k,v in names.items()}
    for n in ast.walk(method(check,'note_reply')):
        if isinstance(n,ast.Name) and n.id in back:n.id=back[n.id]
    assert ast.dump(check)==ast.dump(tree)
    edits=spec['edits']
    assert [t[0]for t in edits]==[2797,7956,8089,8220,8223,8278,11398]
    for targets,pin in [(edits[1:-1],read(p/'decision-Codex.json')['candidate']['sha256']),
                        (edits[1:],'b8f9a0d2b4825df5bd8c57358340f9b650ca890f24b10b1f722b8ceec0c8735b'),(edits,PIN)]:
        out=compact.decode().splitlines(True)
        for pos,pre,post in reversed(targets):
            assert out[pos-1:pos-1+len(pre)]==pre
            out[pos-1:pos-1+len(pre)]=post
        data=''.join(out).encode()
        assert sha(data)==pin
        compile(data,'agent.py','exec')
    check=ast.parse(data)
    for name in ('note_reply','need_stated','read_items'):
        method(check,name).body=method(tree,name).body
    assert ast.dump(tree)==ast.dump(check) and len(data)==META['bytes']<900000
    return data
if __name__=='__main__':
    data=build()
    assert data==(Path(sys.argv[1])/'arms/joint.py').read_bytes()
    if '--install' in sys.argv:
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
