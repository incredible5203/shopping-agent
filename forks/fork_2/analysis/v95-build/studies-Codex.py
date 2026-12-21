"""Run unchanged physical fixtures with the selected program and the matching comparison label."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256
J=Path(__file__).resolve().parent
V=J.parent/'v94-dependencies'
P=J.parent/'v95-plan'
pin='3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82'
def meta(s):return dict(bytes=len(s.encode()),sha256=sha256(s.encode()).hexdigest(),room=899999-len(s.encode()))
def build(a):
    if a=='base93':return (J.parent.parent/'agent_v93.py').read_text()
    assert a=='proof95'
    s=(Path(sys.argv[1])/'arms/proof95.py').read_text()
    assert meta(s)==dict(bytes=899940,sha256=pin,room=59)
    return s
def frozen_source(arm):
    assert arm=='proof95'
    text=Path(sys.argv[1]).read_text()
    assert meta(text)['sha256']==pin
    return text
if __name__=='__main__':
    n=sys.argv.pop(2)
    assert n in ('survival','coastal','cross','retention','panels','compare')
    f=V/(n+'-Codex.py')
    text=f.read_text().replace('linked94','proof95')
    text=text.replace("runpy.run_path(str(J/'trials-Codex.py'))","dict(build=build,meta=meta)").replace("runpy.run_path(str(here/'trials-Codex.py'))","dict(build=build,meta=meta)")
    __file__=str(f)
    exec(compile(text,str(f),'exec'),globals())
