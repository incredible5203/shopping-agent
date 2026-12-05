"""Authenticate the passing SINGLE source gate and supplement, then seal records."""
import ast
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def identity(path):
    body=path.read_bytes()
    return {'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}

freeze=json.loads((HERE/'source-final-v3-freeze.json').read_text())
result=json.loads((HERE/'source-final-v3-result.json').read_text())
invocation=json.loads((HERE/'source-final-v3-invocation.json').read_text())
assert invocation['environment']['ORO_PARITY_ARTIFACTS']=='0'
assert result['exit_code']==0 and result['inputs_unchanged']
assert all(result['junit'][key]==0 for key in ('errors','failures','skipped'))
assert freeze['inputs']==invocation['inputs']==result['inputs_after']
assert all(identity(ROOT/path)==entry for path,entry in freeze['inputs'].items())
assert all(identity(ROOT/HERE.relative_to(ROOT)/(name if name.startswith('source-') else 'source-final-v3'+name))==entry for name,entry in result['outputs'].items())
replay=json.loads((HERE/'completion-final-v3.json').read_text())
assert replay['episodes']==96 and replay['sources_unchanged']
assert replay['source_identities']=={slot:identity(ROOT/'implementations/single_precision'/filename) for slot,filename in [('primary','agent.py'),('alternate','alternate.py')]}
counts={}
for node in ET.parse(HERE/'source-final-v3.xml').iter('testcase'):
    module=node.get('classname','');counts[module]=counts.get(module,0)+1
assert counts.get('tests.test_single_r8_remediation')==612,counts
files=sorted(path for path in HERE.rglob('*') if path.is_file() and '__pycache__' not in path.parts)
files+=[HERE.parent/'single.md',ROOT/'tests/test_single_r8_remediation.py']
files+=[ROOT/'implementations/single_precision'/filename for filename in ['agent.py','alternate.py','README.md','ALTERNATE.md']]
for path in files:
    if path.suffix=='.py':ast.parse(path.read_text())
    if path.suffix=='.json':json.loads(path.read_text())
output=HERE/'seal.json'
with output.open('x') as stream:
    json.dump({'status':'passed_source_validation','gate':'source-final-v3','mode':'source','tests':result['junit'],'new_r8_tests':612,'replay_episodes':96,'source_inputs':freeze['inputs'],'protected_paths_checked':freeze['protected_paths_checked'],'unchanged_model_policy_asts':freeze['model_policy_asts_unchanged'],'files':{str(path.relative_to(ROOT)):identity(path) for path in files},'scope':'Offline source-family evidence only. Root committed-input build and complete artifact gate remain required.'},stream,indent=2);stream.write('\n')
print(json.dumps({'status':'pass','tests':result['junit'],'bound_files':len(files),'new_r8_tests':612,'replay_episodes':96,'protected_paths_checked':freeze['protected_paths_checked']},indent=2))
