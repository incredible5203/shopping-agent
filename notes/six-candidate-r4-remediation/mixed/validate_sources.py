"""Offline source provenance, syntax and unchanged inference-policy checks."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
BASE=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
results={}
for filename in ('agent.py','alternate.py'):
    relative=Path('implementations/mixed_adaptive')/filename
    data=(ROOT/relative).read_bytes()
    current=data.decode('utf-8')
    previous=subprocess.check_output(['git','show',BASE+':'+str(relative)],cwd=ROOT).decode('utf-8')
    tree=ast.parse(current)
    compile(current,str(relative),'exec')
    def policy(text):
        node=next(node for node in ast.parse(text).body if isinstance(node,ast.ClassDef) and node.name=='InferenceModelPolicy')
        return ast.dump(node,include_attributes=False)
    policy_unchanged=policy(current)==policy(previous)
    identity=next(node.value.value for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='IMPLEMENTATION_ID' for target in node.targets))
    assert len(data)<900000 and policy_unchanged
    assert any(isinstance(node,ast.FunctionDef) and node.name=='agent_main' for node in tree.body)
    results[filename]={'path':str(relative),'identity':identity,'utf8_bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'syntax_valid':True,'agent_main_present':True,'inference_model_policy_ast_unchanged':policy_unchanged,'previous_sha256':hashlib.sha256(previous.encode('utf-8')).hexdigest()}
scope=['implementations/mixed_adaptive/agent.py','implementations/mixed_adaptive/alternate.py','tests/test_mixed_r4_remediation.py','notes/six-candidate-r4-remediation/mixed.md','notes/six-candidate-r4-remediation/mixed']
subprocess.run(['git','diff','--check','--',*scope],cwd=ROOT,check=True)
output=ROOT/'notes/six-candidate-r4-remediation/mixed/final-source-gates.out'
test_bytes=output.read_bytes()
report={'diff_check_valid':True,'test_report':{'path':str(output.relative_to(ROOT)),'sha256':hashlib.sha256(test_bytes).hexdigest(),'summary':test_bytes.decode().strip().splitlines()[-1]},'base_commit':BASE,'target':'standalone MIXED sources','paid_inference':False,'network':False,'archived_execution':False,'sources':results}
(ROOT/'notes/six-candidate-r4-remediation/mixed/source-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
