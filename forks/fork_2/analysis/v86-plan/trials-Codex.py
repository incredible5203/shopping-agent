"""Generate disposable interaction trials. No installed files are changed."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
A=J.parent
F=A.parent
S=runpy.run_path(str(J/'stop-Codex.py'))
D=runpy.run_path(str(A/'v85-reassessment/directions-trial-Codex.py'))
base=(F/'agent_v85.py').read_text()
assert __debug__ and sha256(base.encode()).hexdigest()==S['BASE']
def build(arm):
    x=base
    if arm in ('carry','united'):
        return runpy.run_path(str(J/'arrival-Codex.py'))['variant'](S['attributed'](x) if arm=='united' else x,'carry')
    if arm in ('direction','coupled'):x=D['behavior'](x)
    if arm in ('direction','control'):return x
    if arm in ('attributed','coupled'):return S['attributed'](x)
    if arm in ('unsafe','sticky','stop','revised','scoped','limited','strict'):return S['patch' if arm=='stop' else arm](x)
    raise KeyError(arm)
def install(root,arms):
    p=root/'sources.json'
    src=json.loads(p.read_bytes())
    for arm in arms:
        raw=build(arm).encode()
        record=dict(sha256=sha256(raw).hexdigest(),bytes=len(raw),room=899999-len(raw))
        compile(raw,arm,'exec')
        (root/f'arms/{arm}.py').write_bytes(raw)
        src['trials'][arm]=record
        print(arm,record,flush=True)
    p.write_text(json.dumps(src,sort_keys=True))
if __name__=='__main__':install(Path(sys.argv[1]),sys.argv[2:])
