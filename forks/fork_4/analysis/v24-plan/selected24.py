"""Compare the safe revision to its isolated units on the earlier models."""
import json,sys,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate24 as v

UNITS={'new-items':'FG LG FLG','new-prices':'C','new-offers':'T','fresh-product':'FG LG FLG',
       'fresh-payment':'C','final-opening22':'FLG','fresh-shade':'T'}
def run(name):
    command=[sys.executable,'-IB',str(v.HERE/'probe24.py'),name,*UNITS[name].split(),'CFLTG']
    proc=subprocess.run(command,capture_output=True)
    (v.LAB/('selected-'+name+'.log')).write_bytes(proc.stderr)
    proc.check_returncode()
    report=json.loads(proc.stdout)
    assert report['CFLTG']['changes']==report[UNITS[name].split()[-1]]['changes']
    (v.HERE/'out'/('selected-'+name+'.json')).write_bytes(proc.stdout)
    print(name,report['CFLTG']['totals'],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(run,UNITS))
