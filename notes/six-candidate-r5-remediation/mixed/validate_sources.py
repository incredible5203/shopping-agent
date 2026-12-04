"""Bind final MIXED source bytes, unchanged inference policy and offline gates."""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE='0b1e5a649c71b657c33cd8efdefcb2b0939710b2'
sys.path.insert(0,str(ROOT))
import prepare_miners


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def policy(tree):
    nodes=[node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='InferenceModelPolicy']
    assert len(nodes)==1
    return ast.dump(nodes[0],include_attributes=False)


def main():
    destination=HERE/'source-validation.json'
    assert not destination.exists(),'Refusing to overwrite an existing validation'
    result={'base_commit':BASE,'created_utc':datetime.now(timezone.utc).isoformat(),
        'target':'standalone MIXED sources','paid_inference':False,'network':False,'archived_execution':False,'sources':{},'gates':{}}
    expected={'agent.py':'mixed_adaptive.orchestrator.v8','alternate.py':'mixed_adaptive.transaction_workflow.v6'}
    for filename,identity in expected.items():
        relative=Path('implementations/mixed_adaptive')/filename
        data=(ROOT/relative).read_bytes();tree=ast.parse(data.decode('utf-8'))
        prior=subprocess.check_output(['git','show',BASE+':'+str(relative)],cwd=ROOT)
        assert policy(tree)==policy(ast.parse(prior.decode('utf-8')))
        constants={target.id:node.value.value for node in tree.body if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant) for target in node.targets if isinstance(target,ast.Name)}
        assert constants['IMPLEMENTATION_ID']==identity
        result['sources'][filename]={'path':str(relative),'identity':identity,
            'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),
            'previous_sha256':hashlib.sha256(prior).hexdigest(),
            'inference_model_policy_ast_unchanged':True,
            'preflight':prepare_miners.preflight_source(data),
            'inference_policy':prepare_miners.validate_model_contract(data)}
    for stem,count in [('broad-source-gate',1077),('final-new-source-gate',220)]:
        output=HERE/(stem+'.out');xml=HERE/(stem+'.xml')
        suite=ET.parse(xml).getroot().find('testsuite')
        assert suite is not None and int(suite.attrib['tests'])==count
        assert all(int(suite.attrib.get(key,0))==0 for key in ['failures','errors','skipped'])
        result['gates'][stem]={'cases':count,'passed':count,'failures':0,'errors':0,'skipped':0,
            'stdout_sha256':sha(output),'junit_sha256':sha(xml),
            'summary':output.read_text().strip().splitlines()[-1]}
    tests=ROOT/'tests/test_mixed_r5_remediation.py'
    result['new_test']={'path':str(tests.relative_to(ROOT)),'sha256':sha(tests),'cases':220}
    destination.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
