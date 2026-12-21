"""Generate offline v90 candidates on the single checked v89 input."""
from pathlib import Path
from hashlib import sha256
import json,sys,runpy
J=Path(__file__).parent
F=J.parent.parent
pin='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
base=(F/'agent_v89.py').read_text()
assert __debug__ and sha256(base.encode()).hexdigest()==pin and len(base.encode())==899692
load=lambda k:runpy.run_path(str(J/(k+'-Codex.py')))
S,C,V,L=[load(k)for k in ('scope','ceiling','change-trial','caption-trial')]
def build(a):
    s=base
    if a in ('slim','scope','stretch','wide','wait90','repeat90','labels90','full90','actor90','labelwait','revision90','repeated90'):s=V['slim'](s)
    if a in ('scope','wait90','full90','actor90'):s=S['narrow'](s)
    if a in ('stretch','repeat90'):s=S['repeated'](s)
    if a=='wide':s=S['broad'](s)
    if a in ('waiver','wait90','repeat90','labelwait','full90'):s=C['patch'](s)
    if a in ('paired','labels90','actor90'):s=C['paired'](s)
    if a in ('label','labels90','labelwait','full90'):s=L['patch'](s)
    if a=='revision90':s=V['change'](s)
    if a=='repeated90':s=V['repeat'](s)
    if a=='preserve':s=C['preserve'](s)
    assert a in names
    return s
names='base89 slim scope stretch wide waiver wait90 repeat90 paired actor90 preserve label labels90 labelwait full90 revision90 repeated90'.split()
def meta(s):
    b=s.encode()
    return dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'sources.json'
    data=json.loads(path.read_bytes())
    for arm in sys.argv[2:]or names:
        s=build(arm)
        compile(s,arm,'exec')
        (q/f'arms/{arm}.py').write_text(s)
        data['trials'][arm]=meta(s)
        print(arm,meta(s),flush=True)
    path.write_text(json.dumps(data,sort_keys=True))
