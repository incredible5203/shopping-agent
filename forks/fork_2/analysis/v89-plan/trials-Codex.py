"""Generate disposable v89 comparisons. Pin the v88 control before every experiment."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
H=J.parent/'v88-plan'
F=H.parent.parent
pin='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'
base=(F/'agent_v88.py').read_text()
assert __debug__ and sha256(base.encode()).hexdigest()==pin and len(base.encode())==899075
A=runpy.run_path(str(J/'amount-Codex.py'))
R=runpy.run_path(str(H/'renewal-Codex.py'))
V=runpy.run_path(str(J/'revision-trial-Codex.py'))
def build(arm):
    s=base
    if arm in ('factual','joint89','both89','three89'):s=R['trial'](s,'factual')
    if arm=='permanent':s=R['trial'](s,'any-gap')
    if arm in ('amount','joint89','three89','pricechange'):s=A['patch'](s)
    if arm in ('revision','both89','three89','pricechange'):s=V['patch'](s)
    assert arm in ('base88','amount','factual','joint89','permanent','revision','both89','three89','pricechange')
    return s
def meta(s):
    b=s.encode()
    return dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'sources.json'
    data=json.loads(path.read_bytes())
    for arm in sys.argv[2:]:
        s=build(arm)
        compile(s,arm,'exec')
        (q/f'arms/{arm}.py').write_text(s)
        data['trials'][arm]=meta(s)
        print(arm,meta(s),flush=True)
    path.write_text(json.dumps(data,sort_keys=True))
