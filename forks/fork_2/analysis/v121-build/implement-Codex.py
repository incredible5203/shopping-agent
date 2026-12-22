"""Rebuild the approved v121 trial and expire renewal on line removal after the independent seller test."""
from pathlib import Path
import runpy,sys,tempfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v121-plan'
F=A.parent
I=runpy.run_path(str(A/'v120-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
ORIGINAL='7f2e33d7daf2582f841fc40c0153bb27d437c34445c7717f75ff47b9f7f3bcfb'
PLAN='39013e787523e87b8dce0fde2667c110fd09b448'
PIN='091ab1a6429f1547193fc89ce71410ae1324acb3e44bee43b8fde90cef96a4fd'
META=dict(sha256=PIN,bytes=899975,room=24)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    for path in [F/'agent_v120.py',P/'decision-Codex.json',F/'update-plan-agent-v121-Codex-2026-12-22.md']:
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    old=read(P/'decision-Codex.json')
    assert old['control']==I['META'] and old['proposal']['sha256']==ORIGINAL
    for path,h in old['files'].items():assert sha((P/path).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==old['archive']
    with tempfile.TemporaryDirectory()as root:
        q=Path(root)
        t=runpy.run_path(str(P/'bounded-Codex.py'))
        m=t['T']['build'](q)
        assert m['selected']==old['proposal'] and m['base']['sha256']==BASE
        b=(q/'arms/selected.py').read_bytes()
        prev=(q/'arms/previous.py').read_bytes()
        assert sha(prev)==m['previous']['sha256']
        assert prev.replace(b'and not self.needs_now():self.renewed=tn;',b"and':'not in req and not self.needs_now():self.renewed=tn;")==b
        change=runpy.run_path(str(J/'stock-Codex.py'))
        b=change['expire'](change['share'](b.decode())).encode()
    assert len(b)==META['bytes']<900000 and sha(b)==PIN
    compile(b,'agent.py','exec')
    return b
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v121.py').exists()
        assert all(sha((F/p).read_bytes())in (BASE,ORIGINAL) for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
