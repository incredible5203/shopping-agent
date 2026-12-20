"""Replay only matching requests against the exact revised v77 bytes."""
from pathlib import Path
import runpy,sys,json
P=Path(__file__).parent
R=runpy.run_path(str(P.parent/'v77-plan/recorded-Codex.py'))
T=runpy.run_path(str(P/'trials-Codex.py'))
def group(job):return R['group'](job)
if __name__=='__main__':
    assert __debug__
    R['main'].__globals__.update(group=group,G=dict(pin=T['V']['pin'],build=T['build']))
    print(json.dumps(R['main'](*map(Path,sys.argv[1:])),sort_keys=True))
