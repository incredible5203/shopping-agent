"""Rebuild the approved joint trial from immutable v125, with separate names for historical scorer inputs."""
from pathlib import Path
import tempfile,sys,json,runpy,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v126-plan'
F=A.parent
I=runpy.run_path(str(A/'v125-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
PLAN='956bbbf3c8b86d602d297d6b303aba5b856b0386'
PIN='cf4b967a86e0a22e7e877a298e25d8e65bc9fdd8a001ce0996cace83aff39246'
META=dict(sha256=PIN,bytes=899652,room=347)
def build(q=None):
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    source=F/'agent_v125.py'
    for f in (source,P/'decision-Codex.json',F/'update-plan-agent-v126-Codex-2026-12-22.md'):
        assert f.read_bytes()==git('show',PLAN+':'+str(f))
    d=read(P/'decision-Codex.json')
    assert d['control']==BASE==sha(source.read_bytes()) and d['program']==META and d['selected']=='final/combined'
    for name,h in d['files'].items():assert sha((P/name).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==d['archive']
    if q is None:
        with tempfile.TemporaryDirectory()as root:return build(Path(root))
    runpy.run_path(str(P/'trials-Codex.py'))['build'](source,q)
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:assert read(q/'meta.json')==json.loads(z.read('final/meta.json'))
    data=(q/'arms/combined.py').read_bytes()
    assert len(data)==899652<900000 and sha(data)==PIN
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    data=build(Path(sys.argv[1]))
    if '--install'in sys.argv:
        assert not(F/'agent_v126.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
