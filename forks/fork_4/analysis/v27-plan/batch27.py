"""Separate causal probes executed in independent offline Python processes."""
import json,sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate27 as v

def execute(jobs,workers):
    v.LAB.mkdir(exist_ok=True,parents=True)
    def task(name):
        script,*args=jobs[name]
        with (v.LAB/(name+'.log')).open('wb') as log:
            proc=subprocess.run([sys.executable,'-IB',str(v.HERE/(script+'.py')),*args],stdout=subprocess.PIPE,stderr=log)
        if proc.returncode:
            print(name,'failed',flush=True)
            return name
        d=json.loads(proc.stdout)
        (v.HERE/'out'/(name+'.json')).write_bytes(proc.stdout)
        print(name,'changed' if d.get('identical') is False else 'passed',flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        failed=list(filter(None,pool.map(task,jobs)))
    assert not failed,failed


def tasks(paid):
    from anatomy27 import v,ARM
    from carry27 import jobs
    for name in ('build-grants','build-duties','build-questions','build-payments','build-offers',*sorted(v.c.read(v.HERE.parent/'v26-plan/out/verified.json')['panels'])):
        if name=='scope':continue
        units=[]
        if any(k in name for k in ('grant','author','dutie','permission','consent')):units=['Z','A']
        if any(k in name for k in ('question','request','material','compound','words','prompt')):units=['F']
        yield name,['probe27',name,*units,ARM]
    for name in jobs(paid):
        if name!='timing':yield 'kept-'+name,['carry27',name,paid]

if __name__=='__main__':
    jobs=dict(tasks(str(Path(sys.argv[1]).resolve())))
    execute({k:jobs[k] for k in sys.argv[3:]} if sys.argv[3:] else jobs,int(sys.argv[2]))
