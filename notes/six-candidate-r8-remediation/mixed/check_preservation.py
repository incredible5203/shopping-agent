"""Authenticate protected starting bytes, the sole old-test edit and model ASTs."""
from pathlib import Path
import ast,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
before=json.loads((OUT/'before.json').read_text());allowed={'tests/test_mixed_alternate_contracts.py',*[f'implementations/mixed_adaptive/{name}' for name in ('agent.py','alternate.py','README.md','ALTERNATE.md')], 'miners/registry.json','miners/six-candidates.json'}
for folder in ('01_single_precision','02_multi_optimizer','03_mixed_adaptive'):
 allowed.update('miners/'+folder+'/'+name for name in ('agent.py','agent_v1.py','README.md','registry.json'))
protected=[];changed=[]
for row in before['files']:
 path=ROOT/row['path'];data=path.read_bytes()
 if hashlib.sha256(data).hexdigest()==row['sha256'] and len(data)==row['bytes']:protected.append(row['path']);continue
 assert row['path'] in allowed,'Historical byte edit: '+row['path']
 changed.append(row['path'])
old_test=subprocess.check_output(['git','show',before['head']+':tests/test_mixed_alternate_contracts.py'],cwd=ROOT)
assert (ROOT/'tests/test_mixed_alternate_contracts.py').read_bytes()==old_test.replace(b'transaction_workflow.v8',b'transaction_workflow.v9')
policies=[]
for filename in ('agent.py','alternate.py'):
 path='implementations/mixed_adaptive/'+filename;old=subprocess.check_output(['git','show',before['head']+':'+path],cwd=ROOT);new=(ROOT/path).read_bytes()
 saved=next(row for row in before['files'] if row['path']==path);assert hashlib.sha256(old).hexdigest()==saved['sha256']
 def policy(data):return ast.dump(next(node for node in ast.parse(data).body if isinstance(node,ast.ClassDef) and node.name=='InferenceModelPolicy'),include_attributes=False)
 assert policy(old)==policy(new)
 policies.append({'path':path,'utf8_bytes':len(new),'sha256':hashlib.sha256(new).hexdigest(),'model_policy_ast_unchanged':True})
 assert len(new)<900000
record={'starting_commit':before['head'],'original_records':len(before['files']),'unchanged_records':len(protected),'authorised_current_edits':changed,'historical_records_unchanged':True,'sole_existing_test_change':'Current alternate identity v8 to v9; all behavioral assertions byte-preserved','model_policy':policies}
label=sys.argv[1] if len(sys.argv)>1 else 'preservation-final'
with (OUT/(label+'.json')).open('x') as out:json.dump(record,out,indent=2);out.write('\n')
print(json.dumps(record))
