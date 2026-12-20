"""Compare the five factors on identical shorter visit keys, then replay earlier multi-line conversations."""
from pathlib import Path
import runpy,sys,json
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'contrast-Codex.py'))
def evaluate(job):
    q,a=job
    path=q/f'arms/{a}.py'
    d=R['run'](path,True)
    (q/f'slice-{a}.json').write_text(json.dumps(d,sort_keys=True))
    return a,sum(not r['errors']for r in d.values())
def prior(job):
    q,a=job
    saved={}
    for n,folder in [('book','v73-plan/bookbinding'),('wood','v73-build/woodwork')]:
        h=runpy.run_path(str(A/(folder+'-Codex.py')))
        panels=h['work']((q,a))[1]
        saved[n]={group+'/'+k:v for group,p in panels.items()for k,v in p.items()}
    for n in ('gift','pottery'):
        f=runpy.run_path(str(A/f'v78-plan/{n}-Codex.py'))['run']
        p=q/f'arms/{a}.py'
        saved[n]=f(p,'raw')if n=='pottery'else f(p)
    (q/f'earlier-{a}.json').write_text(json.dumps(saved,sort_keys=True))
    return a,{k:sum(not x['errors']for x in r.values())for k,r in saved.items()}
if __name__=='__main__':
    q=Path(sys.argv[1])
    with ProcessPoolExecutor(4)as pool:
        for a,count in pool.map(evaluate,[(q,a)for a in T['arms']]):print(a,count,flush=True)
        for a,count in pool.map(prior,[(q,a)for a in ('a','x','mqwax','local')]):print(a,count,flush=True)
