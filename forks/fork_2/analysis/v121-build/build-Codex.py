"""Run the standard fork builder on the installed source with content-keyed peer decoding."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,gc
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
I=runpy.run_path(str(J/'implement-Codex.py'))
if __name__=='__main__':
    source=I['F']/'agent.py'
    assert __debug__ and sys.flags.isolated and I['sha'](source.read_bytes())==I['PIN']
    tool=runpy.run_path(str(J.parent/'v59-build/builder-Codex.py'))
    tool['check'].__globals__['decode']=lru_cache(2)(tool['decode'].__wrapped__)
    gc.disable()
    try:tool['check'](Path(sys.argv[1]),source,True)
    finally:gc.enable()
