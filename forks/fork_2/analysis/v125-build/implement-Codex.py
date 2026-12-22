"""Rebuild the approved joint trial from immutable v124, with separate names for historical scorer inputs."""
from pathlib import Path
import tempfile,sys,json,runpy,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v125-plan'
F=A.parent
I=runpy.run_path(str(A/'v124-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
PLAN='01baeb8bbe49d17af85a2b720c9ebeb174361643'
PIN='b4ff9c7e3417fbc7cc66d1013094260904c4f965b5474e4798ae9e003c41953d'
META=dict(sha256=PIN,bytes=899989,room=10)
def build(q=None):
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    source=F/'agent_v124.py'
    for f in (source,P/'decision-Codex.json',F/'update-plan-agent-v125-Codex-2026-12-22.md'):
        assert f.read_bytes()==git('show',PLAN+':'+str(f))
    d=read(P/'decision-Codex.json')
    assert d['control']==BASE==sha(source.read_bytes()) and d['program']==META and d['selected']=='final/combined'
    for name,h in d['files'].items():assert sha((P/name).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==d['archive']
    if q is None:
        with tempfile.TemporaryDirectory()as root:return build(Path(root))
    with tempfile.TemporaryDirectory()as scratch:
        temp=Path(scratch)
        runpy.run_path(str(P/'trials-Codex.py'))['build'](source,temp/'next')
        runpy.run_path(str(P/'decision-source-Codex.py'))['build'](temp/'next',q)
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:assert read(q/'meta.json')==json.loads(z.read('final/meta.json'))
    data=(q/'arms/combined.py').read_bytes()
    assert len(data)==899989<900000 and sha(data)==PIN
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    data=build(Path(sys.argv[1]))
    if '--install'in sys.argv:
        assert not(F/'agent_v125.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
