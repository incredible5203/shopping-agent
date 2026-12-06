"""Family-owned source gate, binding exact Python inputs and raw outputs."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
label=sys.argv[1];assert label and all(c.isalnum() or c in '-_' for c in label)
paths=sys.argv[2:] or sorted(str(p.relative_to(ROOT)) for p in (ROOT/'tests').glob('test_single*.py'))+sorted(str(p.relative_to(ROOT)) for p in (ROOT/'tests').glob('test_six_candidate_r1[34]_single*.py'))+['tests/test_specialist_candidate_parity.py']
inputs=[ROOT/'implementations/single_precision'/n for n in ('agent.py','alternate.py')]+list(OUT.glob('*.py'))+[ROOT/p for p in paths]
def hashes():return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
before=hashes();baseline=json.loads((OUT/'before.json').read_text());asts={}
for filename,expected in baseline['protected_asts'].items():
 tree=ast.parse((ROOT/'implementations/single_precision'/filename).read_text());current={}
 for name,want in expected.items():
  nodes=[n for n in ast.walk(tree) if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name]
  assert len(nodes)==1,(filename,name)
  got=hashlib.sha256(ast.dump(nodes[0],include_attributes=False).encode()).hexdigest();current[name]=got
  assert got==want,(filename,name)
 asts[filename]=current
command=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider','--tb=short','--junitxml='+str(OUT/(label+'.xml')),*paths]
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps','ORO_PARITY_ARTIFACTS':'0'}
started=time.monotonic()
with (OUT/(label+'.stdout')).open('x') as out,(OUT/(label+'.stderr')).open('x') as err:result=subprocess.run(command,cwd=ROOT,env=env,stdout=out,stderr=err)
after=hashes();record={'command':command,'environment':{k:env[k] for k in ('PYTHONDONTWRITEBYTECODE','PYTHONPATH','ORO_PARITY_ARTIFACTS')},'returncode':result.returncode,'seconds':time.monotonic()-started,'before':before,'after':after,'stable':before==after,'protected_asts':asts}
with (OUT/(label+'.json')).open('x') as output:json.dump(record,output,indent=2);output.write('\n')
print(json.dumps({'label':label,'returncode':result.returncode,'seconds':record['seconds'],'stable':record['stable']}))
assert result.returncode==0 and record['stable']
