"""Run independent, offline subprocesses. Retain all changed results including adverse arms."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from carry24 import v,ARM,jobs

def tasks(paid):
    for name in jobs(paid):
        yield 'kept-'+name,['carry24',name,paid]
    for name in ('anatomy24','paths24','reach24','overlap24','detail24','window24','carryprice24'):
        yield name,[name]+([paid] if name in ('paths24','reach24') else [])
    for name in ('final-checkout','final-payment','final-claims','final-charge','final-authorization',
                 'final-new-permission','final-new-products','final-new-offers','final-new-payments',
                 'fresh-consent','new-consent'):
        yield name,['probe24',name,ARM]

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
