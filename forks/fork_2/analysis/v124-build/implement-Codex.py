"""Rebuild the approved joint trial from immutable v123, with separate names for historical scorer inputs."""
from pathlib import Path
import tempfile,sys,json,runpy,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v124-plan'
F=A.parent
I=runpy.run_path(str(A/'v123-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
PLAN='647628be7e844a863d2ca47b44a99a5c5ad249a9'
PIN='4adb786399735c7315838b9a1d3993125616cfe63e35d89f9c18682d5952b0a4'
META=dict(sha256=PIN,bytes=899992,room=7)
def build(q=None):
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    source=F/'agent_v123.py'
    for f in (source,P/'decision-Codex.json',F/'update-plan-agent-v124-Codex-2026-12-22.md'):
        assert f.read_bytes()==git('show',PLAN+':'+str(f))
    d=read(P/'decision-Codex.json')
    assert d['control']==BASE==sha(source.read_bytes()) and d['program']==META and d['selected']=='retest/combined'
    for name,h in d['files'].items():assert sha((P/name).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==d['archive']
    if q is None:
        with tempfile.TemporaryDirectory()as root:return build(Path(root))
    with tempfile.TemporaryDirectory()as scratch:
        temp=Path(scratch)
        runpy.run_path(str(P/'trials-Codex.py'))['build'](source,temp/'next')
        runpy.run_path(str(P/'selection-Codex.py'))['build'](temp/'next',temp/'intermediate')
        runpy.run_path(str(P/'approved-Codex.py'))['build'](temp/'intermediate',q)
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:assert read(q/'meta.json')==json.loads(z.read('retest/meta.json'))
    data=(q/'arms/combined.py').read_bytes()
    assert len(data)==899992<900000 and sha(data)==PIN
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    data=build(Path(sys.argv[1]))
    if '--install'in sys.argv:
        assert not(F/'agent_v124.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
