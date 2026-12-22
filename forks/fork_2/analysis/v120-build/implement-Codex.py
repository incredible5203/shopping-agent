"""Reproduce the exact authority-preserving v120 selection from the v119 control."""
from pathlib import Path
import runpy,sys,tempfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v120-plan'
F=A.parent
I=runpy.run_path(str(A/'v119-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
PIN='57e5c6d0354ed438d08cae918ada77371659de0f7db085c4046db38aaf62d0de'
PLAN='007799d677791a027191fdbdccd54939975ee4ac'
META=dict(sha256=PIN,bytes=899963,room=36)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    for path in [F/'agent_v119.py',P/'decision-Codex.json',F/'update-plan-agent-v120-Codex-2026-12-22.md']:
        assert path.read_bytes()==git('show',PLAN+':'+str(path))
    old=read(P/'decision-Codex.json')
    assert old['control']==BASE and old['proposal']==META and not old['release']
    for path,h in old['files'].items():assert sha((P/path).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==old['archive']
    with tempfile.TemporaryDirectory()as root:
        q=Path(root)
        t=runpy.run_path(str(P/'scope-Codex.py'))
        m=t['T']['build'](q)
        assert m['selected']==META and m['base']['sha256']==BASE
        b=(q/'arms/selected.py').read_bytes()
        prev=(q/'arms/previous.py').read_bytes()
        assert sha(prev)==old['superseded']['sha256']
        assert prev.replace(b'if negated:self.pay_term=lim',b'if negated:self.pay_term=lim;self.mandate=ban')==b
    assert len(b)==META['bytes']<900000 and sha(b)==PIN
    compile(b,'agent.py','exec')
    return b
if __name__=='__main__':
    data=build()
    assert (Path(sys.argv[1])/'arms/selected.py').read_bytes()==data
    if '--install'in sys.argv:
        assert not (F/'agent_v120.py').exists()
        assert all(sha((F/p).read_bytes())==BASE for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
    print(META)
