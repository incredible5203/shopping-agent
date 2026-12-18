"""Run independent, offline subprocesses. Retain all changed results including adverse arms."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from carry23 import v,ARM,jobs

def tasks(paid):
    for name in jobs(paid):
        yield 'kept-'+name,['carry23',name,paid]
    for name in ('anatomy23','paths23','reach23','overlap23'):
        yield name,[name]+([paid] if name in ('paths23','reach23') else [])
    for name in ('opening22','checkout','payment','claims','charge','authorization',
                 'new-permission','new-products','new-offers','new-payments'):
        yield 'final-'+name,['probe23',name,ARM]

def run(paid,workers,only):
    v.LAB.mkdir(exist_ok=True,parents=True)
    records=dict(tasks(paid))
    assert not set(only)-records.keys()
    def task(name):
        script,*args=records[name]
        with (v.LAB/(name+'.log')).open('wb') as log:
            proc=subprocess.run([sys.executable,'-IB',str(v.HERE/(script+'.py')),*args],stdout=subprocess.PIPE,stderr=log)
        if proc.returncode:
            print(name,'failed',flush=True)
            return name
        d=json.loads(proc.stdout)
        (v.HERE/'out'/(name+'.json')).write_bytes(proc.stdout)
        print(name,'changed' if d.get('identical') is False else 'passed',flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        failed=list(filter(None,pool.map(task,only or list(records))))
    assert not failed,failed

if __name__=='__main__':run(str(Path(sys.argv[1]).resolve()),int(sys.argv[2]),sys.argv[3:])
