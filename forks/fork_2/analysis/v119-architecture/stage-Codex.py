"""Stage disposable aliases only. Accept the measured schedule trial as a regression reference."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
pick='local_explicit_pause'
def stage(q,d):
    t=runpy.run_path(str(K/'schedule-Codex.py'))
    p=t['P']
    meta=json.loads((q/'meta.json').read_text())
    assert meta[pick]['sha256']=='632a168245f37aa160f11db0cdead1961d0e1e9155629b210b51e2b3aa20994c'
    (d/'arms').mkdir(exist_ok=True,parents=True)
    keep=['base','base110','compact','joined',*t['ARMS']]
    for arm in [*keep,'selected']:
        k=pick if arm=='selected'else arm
        (d/'arms'/f'{arm}.py').write_bytes((q/'arms'/f'{k}.py').read_bytes())
    (d/'meta.json').write_text(json.dumps({arm:meta[arm]for arm in keep}|{'selected':meta[pick]},sort_keys=True,indent=1)+'\n')
    (d/'choice.json').write_text(json.dumps(pick)+'\n')
if __name__=='__main__':stage(*map(Path,sys.argv[1:]))
