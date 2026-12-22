"""Reproduce the installed train v124 candidate gates. Use a separate workspace for reports."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess as sp,sys,os
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
N,K,P=[A/f'v{i}-plan'for i in (124,123,122)]
F=A.parent
def run(t,jobs):
    q=t/'approved'
    z=t/'retest'
    h=t/'projected'
    w=F/'agent.py'
    for d in (z,h,t/'owners',t/'again'):d.mkdir(exist_ok=True,parents=True)
    assert w.read_bytes()==(q/'arms/combined.py').read_bytes()
    def task(name,script,*args,seed=None):
        cmd=['python3','-IB']if seed is None else['python3','-B','-P','-s']
        env=os.environ.copy()
        if seed is not None:env['PYTHONHASHSEED']=str(seed)
        log=t/(name+'.log')
        with log.open('wb')as out:
            sp.run([*cmd,script,*args],stdout=out,stderr=sp.STDOUT,env=env,check=True)
        (t/(name+'.done')).touch()
        print(name,flush=True)
    def job(n):
        if n=='profile':
            task(n,J/'profile-Codex.py',w)
            task('index',J/'index-Codex.py',w)
        elif n=='repeat':task(n,J/'profile-Codex.py','--repeat',t/'again',w)
        elif n=='owners':
            for seed in (0,11):task('owner'+str(seed),J/'owners-Codex.py',t/'owners',seed=seed)
            task(n,J/'owners-Codex.py',t/'owners','--compare')
        elif n in ('full','screen','dialogue','approval','products','constraints','revisions'):
            task(n,N/'history-Codex.py',q,h,n)
        elif n=='mixed':
            task(n,P/'mixed-Codex.py',q,z,'combined')
            task('isolated',K/'isolated-Codex.py',q,z)
        elif n=='mapping':task(n,N/'relations-Codex.py',q,z,'combined')
        elif n=='challenge':
            task(n,N/'controls-Codex.py',q,z,n)
            for x in ('joint','omission'):job(x)
        elif n=='controls':task(n,N/'controls-Codex.py',q,z,'stale','resources','timing','expiry')
        elif n=='additional':task(n,N/'controls-Codex.py',q,z,'ceiling','wording','extra','fresh','negation','separate','holdout','unseen')
        elif n in ('air','conditions','transition','joint','omission'):task(n,P/'panels-Codex.py',q,z,n,'share','combined')
        elif n in ('merchants','cross'):task(n,P/(n+'-Codex.py'),q,z,'share','combined')
        elif n=='retry':task(n,P/'retry-Codex.py',q,z)
        elif n=='transfer':task(n,N/'transfer-Codex.py',q,z,'share','combined')
        elif n=='watch':task(n,N/'watch-Codex.py',q,z,'combined')
        else:
            assert n in ('entry','orders','edge','validation','tariffs','more')
            task(n,N/'entry-Codex.py',q,z,n,'combined')
    if not jobs:
        task('prepare',N/'history-Codex.py',q,h,'prepare')
        jobs='full screen profile mixed owners repeat dialogue controls mapping challenge additional approval revisions constraints products entry orders validation tariffs edge more transfer watch air conditions transition cross merchants retry'.split()
    with ThreadPoolExecutor(7)as pool:list(pool.map(job,jobs))
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2:])
