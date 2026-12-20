"""Re-run the same 39 direct two-line orders on every subset. Each worker owns separate agents."""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'workshop-Codex.py'))
def evaluate(job):
    q,a=job
    path=q/f'arms/{a}.py'
    d=R['run'](path,True)
    (q/f'small-{a}.json').write_text(json.dumps(d,sort_keys=True))
    return a,sum(not r['errors']for r in d.values())
if __name__=='__main__':
    q=Path(sys.argv[1])
    arms=sys.argv[2:]or T['arms']
    with ProcessPoolExecutor(6)as pool:
        for a,count in pool.map(evaluate,[(q,a)for a in arms]):print(a,count,flush=True)
