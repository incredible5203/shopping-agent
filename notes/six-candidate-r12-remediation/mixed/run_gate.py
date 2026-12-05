"""Create-once offline MIXED source gate with exact input/output hashes."""
from __future__ import annotations
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
label=sys.argv[1]
paths=sorted(ROOT.glob('tests/test_mixed*.py')) if len(sys.argv)==2 else [ROOT/arg for arg in sys.argv[2:]]
inputs=[ROOT/'implementations/mixed_adaptive/agent.py',ROOT/'implementations/mixed_adaptive/alternate.py',Path(__file__),*paths]
def digest(path):
    data=path.read_bytes()
    return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def inventory():return {str(path.relative_to(ROOT)):digest(path) for path in inputs}
def write(suffix,value):
    with (HERE/(label+suffix)).open('x') as out:json.dump(value,out,indent=2);out.write('\n')
before=inventory();write('.before.json',before)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0',PYTHONPATH='/tmp/oro-private-test-deps')
cmd=[sys.executable,'-m','pytest','-q',*[str(path.relative_to(ROOT)) for path in paths],'--tb=short']
started=time.monotonic()
with (HERE/(label+'.stdout')).open('x') as out,(HERE/(label+'.stderr')).open('x') as err:
    completed=subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=err)
after=inventory();write('.after.json',after)
result={'command':cmd,'cwd':str(ROOT),'env':{k:env[k] for k in ('PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS','PYTHONPATH')},'exit':completed.returncode,'seconds':time.monotonic()-started,'stable':before==after,'changed':[p for p in before if before[p]!=after[p]],'stdout':digest(HERE/(label+'.stdout')),'stderr':digest(HERE/(label+'.stderr'))}
write('.json',result);print(json.dumps(result,indent=2))
raise SystemExit(completed.returncode or int(before!=after))
