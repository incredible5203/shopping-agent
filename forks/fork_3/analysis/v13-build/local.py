"""Run unchanged public readers and v13-specific contrasts. Keep raw exits for adjudication."""
from hashlib import sha256
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'v11-build'
V12 = HERE.parent/'v12-build'


def run(tenth,parent,neutral,source):
    pin = sha256(source.read_bytes()).hexdigest()
    assert __debug__ and sha256(parent.read_bytes()).hexdigest()==runpy.run_path(str(HERE/'build.py'))['PARENT']
    dest = source.parent
    readers = dict(public=[OLD/'public_checks.py',source,dest/'public','--jobs','3'],
                   independent=[V12/'independent/review.py','--detail',source],
                   cross=[V12/'interactions.py',source],shared=[OLD/'shared_checks.py',tenth,parent,source],
                   inventory=[OLD/'inventory.py',parent,neutral,source],extra=[V12/'extra.py',source],
                   options=[HERE/'options/check.py',source],decisions=[HERE/'decisions.py',source,pin])
    for key in ('facts','endings'):
        readers[key]=[HERE/key/'check.py',source,pin]
    for key in ('checks','limits_checks','bill_cases','consent_checks'):
        readers[key]=[V12/(key+'.py'),source,pin]
    def trial(name):
        script,*args=readers[name]
        output=dest/(name+('.log' if name=='public' else '.json'))
        with output.open('xb') as f:
            status=subprocess.run([sys.executable,'-IB',script,*args],stdout=f,timeout=1800).returncode
        print(name,status,flush=True)
        return name,dict(exit=status,reader=sha256(script.read_bytes()).hexdigest())
    with ThreadPoolExecutor(max_workers=3) as pool:
        exits=dict(pool.map(trial,readers))
    assert sha256(source.read_bytes()).hexdigest()==pin
    (dest/'public-readers.json').write_text(json.dumps(dict(sha256=pin,results=exits),indent=2)+'\n')
    assert all(row['exit']==0 or row['exit']==1 and name in ('public','consent_checks') for name,row in exits.items()),exits


if __name__=='__main__':
    run(*[Path(p).resolve() for p in sys.argv[1:]])
