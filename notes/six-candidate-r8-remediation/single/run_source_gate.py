"""Run and bind the final offline SINGLE family gate without evidence overwrite."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
START='fb006ca'
LABEL=sys.argv[1] if len(sys.argv)>1 else 'source-final'
assert LABEL.replace('-','').isalnum()
paths=[Path('implementations/single_precision')/name for name in ('agent.py','alternate.py')]
paths+=sorted(Path('tests').glob('test_single*.py'))
paths+=list(map(Path,['tests/test_specialist_candidate_parity.py','tests/test_r3_recorded_tf6.py','tests/test_independent_family_contracts.py','tests/round4_cart_world.py','tests/r3_tf6_world.py']))
paths=sorted(set(paths))

def identity(path):
    body=(ROOT/path).read_bytes()
    return {'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}

def new(name,value):
    target=HERE/(LABEL+name)
    with target.open('x') as stream:json.dump(value,stream,indent=2);stream.write('\n')

inputs={str(path):identity(path) for path in paths}
for path in paths:ast.parse((ROOT/path).read_text())
cmd=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider']
cmd+=sorted(str(path) for path in Path('tests').glob('test_single*.py'))
cmd+=['tests/test_specialist_candidate_parity.py','tests/test_r3_recorded_tf6.py','-k','not multi_optimizer and not mixed_adaptive','--junitxml='+str(HERE/(LABEL+'.xml'))]
env={**os.environ,'PYTHONPATH':'/tmp/oro-private-test-deps','PYTHONDONTWRITEBYTECODE':'1','ORO_PARITY_ARTIFACTS':'0'}
assert not (HERE/(LABEL+'.xml')).exists()
new('-invocation.json',{'command':cmd,'cwd':str(ROOT),'environment':{key:env[key] for key in ('PYTHONPATH','PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS')},'inputs':inputs,'starting_checkpoint':START})
started=time.monotonic()
with (HERE/(LABEL+'.out')).open('xb') as out,(HERE/(LABEL+'.err')).open('xb') as err:
    result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=err)
attrs=[node.attrib for node in ET.parse(HERE/(LABEL+'.xml')).iter('testsuite')]
counts={key:sum(int(row.get(key,0)) for row in attrs) for key in ('tests','failures','errors','skipped')}
after={str(path):identity(path) for path in paths}
new('-result.json',{'command':cmd,'exit_code':result.returncode,'seconds':round(time.monotonic()-started,3),'junit':counts,'inputs_unchanged':inputs==after,'inputs_after':after,'outputs':{name:identity((HERE/(LABEL+name)).relative_to(ROOT)) for name in ('.xml','.out','.err')}})
assert result.returncode==0 and inputs==after and all(counts[key]==0 for key in ('failures','errors','skipped'))
# Authenticate earlier family tests/reviews/bases against their immutable Git
# objects. The newly authored R8 test has no historical assertion to replace.
tracked=subprocess.run(['git','ls-tree','-r','--name-only',START],cwd=ROOT,check=True,capture_output=True,text=True).stdout.splitlines()
protected=[path for path in tracked if path.startswith(('miners/01_single_precision/baselines/','miners/01_single_precision/controls/','notes/wesley-six-candidate-r8-assessment/single/')) or path.startswith('tests/test_single') or path=='miners/01_single_precision/REVIEW_Wesley_six_candidates_r8.md']
for path in protected:
    original=subprocess.run(['git','show',START+':'+path],cwd=ROOT,check=True,capture_output=True).stdout
    assert (ROOT/path).read_bytes()==original,path
for path in ('implementations/single_precision/agent.py','implementations/single_precision/alternate.py'):
    current=ast.parse((ROOT/path).read_text())
    previous=ast.parse(subprocess.run(['git','show',START+':'+path],cwd=ROOT,check=True,capture_output=True,text=True).stdout)
    policy=lambda tree:ast.dump(next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='InferenceModelPolicy'),include_attributes=False)
    assert policy(current)==policy(previous),path
    assert (ROOT/path).stat().st_size<900000
new('-freeze.json',{'inputs':inputs,'result':identity((HERE/(LABEL+'-result.json')).relative_to(ROOT)),'protected_paths_checked':len(protected),'model_policy_asts_unchanged':True,'mode':'source','tests':counts})
print(json.dumps({'status':'pass','tests':counts,'input_paths':len(inputs),'protected_paths_checked':len(protected)}))
