"""Run offline panels with independent module paths and separate logs."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate22 as v

GROUPS={
    'recheck22':'interface prior intersections replay authority reversal timing',
    'kept22':'payment choices shortages challenge',
    'adjacent22':'choice16 stock16 entry16',
    'repeat22':'inventory endings dialogue groups17 width17 shop17',
    'panels22':'checkout display entry stores payment fields refresh approval source',
    'boundaries22':'claims charge authorization',
}
# The two payment suites have different fixtures.
SINGLE='evidence22 anatomy22 scope22 paths22 reach22 overlap22 extended22 permission22 opening22 owner22 rank22 delivery22 transport22 phrasing22'.split()
def jobs(paid):
    for name in SINGLE:
        yield name,[name]+([paid] if name in ('paths22','reach22') else [])
    for script,tests in GROUPS.items():
        for test in tests.split():
            label='payment15' if script=='kept22' and test=='payment' else test
            yield label,[script,test,paid]

def run(paid,workers,only):
    lab=v.LAB/'panel-logs'
    lab.mkdir(exist_ok=True,parents=True)
    records=dict(jobs(paid))
    assert not set(only)-records.keys()
    def task(name):
        script,*args=records[name]
        with (lab/(name+'.log')).open('wb') as log:
            proc=subprocess.run([sys.executable,'-IB',str(v.HERE/(script+'.py')),*args],stdout=subprocess.PIPE,stderr=log)
        if proc.returncode:
            print(name,'failed',flush=True)
            return name
        json.loads(proc.stdout)
        (v.HERE/'out'/(name+'.json')).write_bytes(proc.stdout)
        print(name,'passed',flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        failed=list(filter(None,pool.map(task,only or list(records))))
    assert not failed,failed

if __name__=='__main__':run(str(Path(sys.argv[1]).resolve()),int(sys.argv[2]),sys.argv[3:])
