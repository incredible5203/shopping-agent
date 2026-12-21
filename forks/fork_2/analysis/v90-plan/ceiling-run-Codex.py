"""Generate and run v90 price alternatives, two workers, from private/oro."""
from pathlib import Path
from multiprocessing import get_context
from hashlib import sha256
import sys,runpy,json,lzma
J=Path(__file__).parent
D=Path('forks/fork_2/analysis/v89-plan')
G=runpy.run_path(str(J/'ceiling-Codex.py'))
R=runpy.run_path(str(D/'amount-check-Codex.py'))
A=R['G']['A']
sha,pack,norm=R['sha'],R['pack'],R['norm']
def specs(name):
    if name in R['names']:return R['G']['inputs'](name)
    if name=='authority':return runpy.run_path(str(D/'authority-probe-Codex.py'))['cases']()
    if name=='waiver':return runpy.run_path(str(D/'amount-waiver-Codex.py'))['make']()
    return runpy.run_path(str(J/'ceiling-fresh-Codex.py'))['make'](A,name)
def sources(v,arms):
    s=v.read_text()
    assert sha(s.encode())==G['PIN'] and sys.flags.isolated and __debug__ and sys.dont_write_bytecode
    return {n:G['make'](s,n)for n in arms}
def run(job):
    q,name,arm=job
    if name in R['names']:return R['G']['run'](job)
    if name in ('authority','waiver'):
        module=runpy.run_path(str(D/('authority-probe-Codex.py'if name=='authority'else'amount-waiver-Codex.py')))
        cs=module['cases'if name=='authority'else'make']()
        driver=module['A']
    else:
        cs=specs(name)
        driver=A
    data=driver['run_arm']((arm,q/'arms'/(arm+'.py'),cs))
    (q/f'{name}-{arm}.json').write_bytes(pack(data))
    print(name,arm,len(cs),sum(not r['errors'] for r in data.values()),flush=True)
def main(q,v,arms,names):
    d=q/'arms'
    d.mkdir(exist_ok=True,parents=True)
    for n,t in sources(v,arms).items():(d/f'{n}.py').write_text(t)
    with get_context('fork').Pool(2)as pool:pool.map(run,[(q,n,a)for n in names for a in arms],chunksize=1)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3].split(','),sys.argv[4:])
