"""Rebuild v119 from the frozen source, reopening the resource constraint in the approved design."""
from pathlib import Path
import runpy,sys,json,ast
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v119-plan'
U=A/'v119-architecture'
F=A.parent
I=runpy.run_path(str(A/'v118-build/implement-Codex.py'))
read,git,sha,BASE,method=[I[k]for k in ('read','git','sha','PIN','method')]
PIN='4387252547d3c2ce372137ecd7965df316f33390f2c238fad9070e891d696fc2'
PLAN='09c713960538403e77d69e9e72f5485171eb061b'
META=dict(sha256=PIN,bytes=898914,room=1085)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    for path in (F/'agent_v118.py',F/'agent_v118.json',P/'decision-Codex.json',U/'audit-Codex.json',F/'update-plan-agent-v119-Codex-2026-12-22.md'):
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    audit=read(U/'audit-Codex.json')
    assert audit['control']==BASE and not audit['release']
    for path,digest in audit['scripts'].items():assert sha((U/path).read_bytes())==digest
    assert sha((U/'observations-Codex.zip').read_bytes())==audit['archive']
    for name,pin in read(P/'decision-Codex.json')['files'].items():assert sha((P/name).read_bytes())==pin
    T=runpy.run_path(str(J/'trials-Codex.py'))
    src=dict(T['all_sources']())
    assert sha(src['base'].encode())==BASE
    b=src['selected'].encode()
    assert len(b)==META['bytes']<900000 and sha(b)==PIN
    # Factoring is checked by inverse expansion in the original compact() on all three steps.
    assert T['one'](T['one'](src['reference'],T['stop'].splitlines()[1],T['stop']),T['stop'],T['stop'].splitlines()[1])==src['reference']
    compile(b,'agent.py','exec')
    return b
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v119.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
