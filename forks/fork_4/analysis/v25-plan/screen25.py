"""Separate causal probes executed in independent offline Python processes."""
import json,sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate25 as v

PILOTS={
  'new-items':'A AG B Y K R N BYKR ABYKRNG U X',
  'new-compounds':'A AG BYKR ABYKRNG U',
  'additional':'A AG BYKR ABYKRNG',
  'new-prices':'S W P SP E SPE',
  'new-offers':'T V',
  'buyer':'A AG B Y K R BYKR ABYKRNG U X',
  'built-new-items':'AG BYKR ABYKRNG',
  'fresh-product':'AG BYKR ABYKRNG',
  'extra-shade':'T V',
  'extra-price':'S W P SP',
  'final-opening22':'AG BYKR ABYKRNG',
}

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

if __name__=='__main__':
    jobs={'pilot-'+k:['probe25',k,*s.split()] for k,s in PILOTS.items()}
    for k in ('receipts','words','offers'):jobs['pilot-'+k]=['counter25',k]
    execute({k:jobs[k] for k in sys.argv[2:]} if sys.argv[2:] else jobs,int(sys.argv[1]))
