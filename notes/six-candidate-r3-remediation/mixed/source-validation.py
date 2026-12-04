"""Read-only source/preflight/policy binding for the mixed round-three repair."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
import prepare_miners
OLD='d017022438be9dd40bcf8b6ae7ce965fa1774b50'
records=[]
for filename in ('agent.py','alternate.py'):
    relative=Path('implementations/mixed_adaptive')/filename
    source=(ROOT/relative).read_bytes()
    old=subprocess.check_output(['git','show',OLD+':'+str(relative)],cwd=ROOT)
    def policy(payload):
        return ast.dump(next(node for node in ast.parse(payload).body if isinstance(node,ast.ClassDef) and node.name=='InferenceModelPolicy'),include_attributes=False)
    records.append({'path':str(relative),'preflight':prepare_miners.preflight_source(source),'models':prepare_miners.validate_model_contract(source),'model_policy_ast_unchanged':policy(source)==policy(old),'comparison_commit':OLD})
assert all(row['model_policy_ast_unchanged'] for row in records)
print(json.dumps({'sources':records,'new_test':prepare_miners.recorded_file(ROOT/'tests/test_mixed_r3_remediation.py'),'generated_artifacts_checked':False,'source_only':True},indent=2))
