"""Rebuild the approved joint trial from immutable v122, with separate names for historical scorer inputs."""
from pathlib import Path
import tempfile,sys,json,runpy,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v123-plan'
F=A.parent
I=runpy.run_path(str(A/'v122-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
PLAN='4fcda604e0a337c2f0b403056c1927dd74af112c'
PIN='5a3a12d65b8e8a58ebb575f98ee79b50284d1b417c48fd4b861281e909730e42'
META=dict(sha256=PIN,bytes=899931,room=68)
def build(q=None):
    assert sys.version_info[:2]==(3,12) and sys.flags.isolated and __debug__
    source=F/'agent_v122.py'
    for f in (source,P/'decision-Codex.json',F/'update-plan-agent-v123-Codex-2026-12-22.md'):
        assert f.read_bytes()==git('show',PLAN+':'+str(f))
    d=read(P/'decision-Codex.json')
    assert d['control']==BASE==sha(source.read_bytes()) and d['program']==META and d['selected']=='pick/combined'
    for name,h in d['files'].items():assert sha((P/name).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==d['archive']
    if q is None:
        with tempfile.TemporaryDirectory()as root:return build(Path(root))
    with tempfile.TemporaryDirectory()as scratch:
        temp=Path(scratch)
        runpy.run_path(str(P/'trials-Codex.py'))['build'](source,temp/'next')
        for s in ('scopes','second'):runpy.run_path(str(P/(s+'-Codex.py')))['build'](temp/'next')
        runpy.run_path(str(P/'selected-Codex.py'))['build'](temp/'next',temp/'proposal')
        runpy.run_path(str(P/'choice-Codex.py'))['build'](temp/'proposal',q)
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:assert read(q/'meta.json')==json.loads(z.read('programs/pick.json'))
    data=(q/'arms/combined.py').read_bytes()
    assert len(data)==899931<900000 and sha(data)==PIN
    compile(data,'agent.py','exec')
    return data
def history(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for arm,path,m in [('base',F/'agent_v122.py',I['META']),('selected',F/'agent.py',META),
        ('base110',F/'agent_v110.py',read(A/'v122-build/history-Codex.json')['programs']['base110'])]:
        b=path.read_bytes()
        assert sha(b)==m['sha256']
        (q/'arms'/(arm+'.py')).write_bytes(b)
        records[arm]=m
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    data=build(Path(sys.argv[1]))
    if '--install'in sys.argv:
        assert not(F/'agent_v123.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
        history(Path(sys.argv[2]))
