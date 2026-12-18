"""Separate causal probes executed in independent offline Python processes."""
import json,sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate26 as v

PILOTS={
  'physical-authorization':'A C K KJ NJ R',
  'physical-duties':'A K KJ NJ R',
  'physical-payments':'D F DF S U SU W',
  'physical-materials':'H Q HQL',
  'physical-questions':'Q B L P QP QPL QPI X QPIX',
  'physical-offers':'M T V',
  'receipts':'D F W E',
  'final-questions':'B L QP QPL',
  'prompt':'B L QP QPL',
  'words':'Q H L QPLH',
  'offers':'M T V',
  'extra-grants':'A C K KJ NJ R',
  'extra-requests':'B L Q P H QPLH QPI X QPIX QPIXH',
  'extra-tones':'M T V',
  'extra-receipts':'D F DF S U SU E W'}
EXTRAS={'extra-grants','extra-requests','extra-tones','extra-receipts'}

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
    jobs={'pilot-'+k:['negative26' if k in EXTRAS else 'probe26',k[6:] if k in EXTRAS else k,*s.split()] for k,s in PILOTS.items()}
    execute({k:jobs[k] for k in sys.argv[2:]} if sys.argv[2:] else jobs,int(sys.argv[1]))
