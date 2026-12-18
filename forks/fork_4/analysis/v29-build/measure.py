"""Isolate physical panel executions and retain their equality witnesses."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from physical import FILES, LAB, jobs as tasks, builder

def run(label,paid,workers,only):
    logs=LAB/'panels'
    logs.mkdir(parents=True,exist_ok=True)
    jobs=tasks()
    assert len(set(jobs))==len(jobs)==121 and label in FILES
    collect=only==['--collect']
    assert collect or not set(only)-set(jobs)
    def task(name):
        log=logs/(label+'-'+name)
        with log.with_suffix('.log').open('wb') as err:
            proc=subprocess.run([sys.executable,'-IB',str(builder.HERE/'physical.py'),label,name,paid],
                                stdout=subprocess.PIPE,stderr=err)
        if proc.returncode:
            print(label,name,'failed',flush=True)
            return name
        result=json.loads(proc.stdout)
        assert result['panel']==name and result['sha256']==builder.PIN
        log.with_suffix('.json').write_bytes(proc.stdout)
        print(label,name,'passed',flush=True)
    if not collect:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            failed=list(filter(None,pool.map(task,only or jobs)))
        assert not failed,failed
        if only and any(not (logs/(label+'-'+n+'.json')).exists() for n in jobs):
            return
    table={name:json.loads((logs/(label+'-'+name+'.json')).read_bytes()) for name in jobs}
    assert all(t['sha256']==builder.PIN and t['panel']==k and t['file']==str(FILES[label].relative_to(builder.v.c.ROOT))
               for k,t in table.items())
    (builder.HERE/'out'/('jobs-'+label+'.json')).write_text(json.dumps(table,sort_keys=True,indent=2)+'\n')

if __name__=='__main__':run(sys.argv[1],str(Path(sys.argv[2]).resolve()),int(sys.argv[3]),sys.argv[4:])
