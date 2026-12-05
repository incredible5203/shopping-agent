"""Bind stable family source/tests and retain complete native gate outputs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
label=sys.argv[1]
tests=sys.argv[2:] or [str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests').glob('test_multi*.py'))]+['tests/test_specialist_candidate_parity.py']
inputs=[ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py')]+[ROOT/name for name in tests]
before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
record={'before':before,'tests':tests,'command':[sys.executable,'-B','-m','pytest','-q',*tests,'--junitxml='+str(OUT/(label+'.xml'))]}
env=dict(os.environ,PYTHONPATH='/tmp/oro-private-test-deps',PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0')
record['environment']={k:env[k] for k in ('PYTHONPATH','PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS')}
(OUT/(label+'.json')).write_text(json.dumps(record,indent=2)+'\n')
start=time.monotonic()
with (OUT/(label+'.stdout')).open('wb') as stdout,(OUT/(label+'.stderr')).open('wb') as stderr:
    result=subprocess.run(record['command'],cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
record.update(returncode=result.returncode,elapsed_seconds=time.monotonic()-start,after={str(p.relative_to(ROOT)):sha(p) for p in inputs})
record['inputs_stable']=record['before']==record['after']
record['stdout_sha256']=sha(OUT/(label+'.stdout'));record['stderr_sha256']=sha(OUT/(label+'.stderr'))
if (OUT/(label+'.xml')).exists():
    suites=ET.parse(OUT/(label+'.xml')).getroot().findall('testsuite')
    record['counts']={key:sum(int(s.get(key,0)) for s in suites) for key in ('tests','failures','errors','skipped')}
(OUT/(label+'.json')).write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:record[k] for k in ('returncode','inputs_stable','elapsed_seconds','counts') if k in record},indent=2))
