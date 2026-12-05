"""Family-owned source gates; retain failed and stable run inventories."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def bound():
    paths=[*sorted((ROOT/'tests').glob('test_multi*.py')),
           ROOT/'tests/test_specialist_candidate_parity.py',
           *sorted((ROOT/'implementations/multi_optimizer').glob('*.py')),
           Path(__file__)]
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


if __name__=='__main__':
    label,*args=sys.argv[1:]
    before=bound();started=time.monotonic()
    command=[sys.executable,'-m','pytest','-q',*args]
    env={**os.environ,'ORO_PARITY_ARTIFACTS':'0','PYTHONDONTWRITEBYTECODE':'1',
         'PYTHONPATH':'/tmp/oro-private-test-deps'}
    with (HERE/(label+'.stdout')).open('w') as out,(HERE/(label+'.stderr')).open('w') as err:
        completed=subprocess.run(command,cwd=ROOT,env=env,stdout=out,stderr=err)
    after=bound()
    report={'argv':command,'environment':{k:env[k] for k in ('ORO_PARITY_ARTIFACTS','PYTHONDONTWRITEBYTECODE','PYTHONPATH')},
            'returncode':completed.returncode,'seconds':time.monotonic()-started,
            'before':before,'after':after,'stable':before==after}
    (HERE/(label+'.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('returncode','seconds','stable')}),flush=True)
    raise SystemExit(completed.returncode or (0 if report['stable'] else 2))
