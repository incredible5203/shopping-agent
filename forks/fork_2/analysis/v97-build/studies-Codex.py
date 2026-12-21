"""Run unchanged physical fixtures with the selected program and the matching comparison label."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256
J=Path(__file__).resolve().parent
V=J.parent/'v94-dependencies'
P=J.parent/'v96-plan'
pin='3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288'
def meta(s):return dict(bytes=len(s.encode()),sha256=sha256(s.encode()).hexdigest(),room=899999-len(s.encode()))
def build(a):
    if a=='base93':return (J.parent.parent/'agent_v93.py').read_text()
    assert a=='pair97'
    s=(Path(sys.argv[1])/'arms/pair97.py').read_text()
    assert meta(s)==dict(bytes=899879,sha256=pin,room=120)
    return s
def frozen_source(arm):
    assert arm=='pair97'
    text=Path(sys.argv[1]).read_text()
    assert meta(text)['sha256']==pin
    return text
if __name__=='__main__':
    n=sys.argv.pop(2)
    assert n in ('survival','coastal','cross','retention','panels','compare')
    f=V/(n+'-Codex.py')
    text=f.read_text().replace('linked94','pair97')
    text=text.replace("runpy.run_path(str(J/'trials-Codex.py'))","dict(build=build,meta=meta)").replace("runpy.run_path(str(here/'trials-Codex.py'))","dict(build=build,meta=meta)")
    __file__=str(f)
    exec(compile(text,str(f),'exec'),globals())
