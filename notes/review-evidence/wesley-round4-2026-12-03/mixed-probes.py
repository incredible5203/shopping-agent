"""Read-only mixed-control recheck; all runtime replies are supplied in memory.

Only our preserved current control is executed. Historical probes are imported
as helpers without running their file-writing main functions. Archived agents
and frozen v1 sources are neither imported nor executed.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch


PRIVATE=Path(__file__).resolve().parents[3]
CONTROL=PRIVATE/'miners/03_mixed_adaptive/agent.py'
REVIEW=PRIVATE/'miners/03_mixed_adaptive/REVIEW_Wesley_round4.md'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def identity(path):
    payload=path.read_bytes()
    return {'path':str(path.relative_to(PRIVATE)),'bytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest()}


class Normalize(ast.NodeTransformer):
    """Independent exact-function diagnostic; this is not ORO's detector."""
    def generic_visit(self,node):
        node=super().generic_visit(node)
        for field in ('id','arg','attr','name','asname','module'):
            value=getattr(node,field,None)
            if isinstance(value,str):
                setattr(node,field,'identifier')
        if isinstance(node,ast.Constant):
            node.value=None
            node.kind=None
        if isinstance(node,(ast.Global,ast.Nonlocal)):
            node.names=['identifier']*len(node.names)
        return node


def function_structures(payload):
    tree=ast.parse(payload.decode('utf-8'))
    rows=[]
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            size=sum(1 for _ in ast.walk(node))
            if size>=25:
                normalized=Normalize().visit(deepcopy(node))
                key=hashlib.sha256(ast.dump(normalized,include_attributes=False).encode()).hexdigest()
                rows.append({'function':node.name,'line':node.lineno,'nodes':size,'normalized_ast':key})
    return {'classes':[node.name for node in tree.body if isinstance(node,ast.ClassDef)],'functions':rows}


def main():
    control_manifest=json.loads((PRIVATE/'miners/refactor-control.json').read_text())
    protected=[PRIVATE/row['path'] for row in control_manifest['files']]+[REVIEW]
    before={str(path):path.read_bytes() for path in protected}
    for row in control_manifest['files']:
        actual=identity(PRIVATE/row['path'])
        assert actual['bytes']==row['bytes'] and actual['sha256']==row['sha256']
    routing=load('round4_mixed_routing_helpers',PRIVATE/'notes/review-evidence/wesley-round3-2026-12-03/routing-probes.py')
    plain=load('round4_mixed_plain_helpers',PRIVATE/'notes/review-evidence/wesley-round2-2026-12-03/plain-probes.py')
    optimizer=load('round4_mixed_optimizer_helpers',PRIVATE/'notes/review-evidence/wesley-round2-2026-12-03/optimizer-probes.py')
    module=routing.load_bundle(CONTROL,'round4_control')
    output={'method':'Current mixed control only; memory-supplied verbose proxy and synthetic state probes. No network, inference service, practice world, wallet, submission, archived/frozen agent execution or source mutation.',
            'control':identity(CONTROL),'review':identity(REVIEW),'routing':{},'plain':plain.probes(module)}
    output['routing']['M1_local_default']=routing.exercise(module,pin='deepseek-ai/DeepSeek-V3.2-TEE')
    output['routing']['M2_unsupported_provider']=routing.exercise(module,provider='chutes')
    output['routing']['valid_default']=routing.exercise(module)
    output['routing']['M3_accounting']=routing.account_cases(module)
    output['routing']['M4_actor_400_then_planner']=routing.exercise(module,actor_error=400,stop_after=8)
    with patch.dict('os.environ',{'INFERENCE_PROVIDER':'openrouter','SANDBOX_MODEL':''}):
        policy=module.InferenceModelPolicy()
        policy.account(policy.LIGHT,{'error':{'code':429},'usage':{'cost':0}})
        output['routing']['M3_error_with_explicit_zero_receipt']={'cost_unknown_calls':policy.cost_unknown_calls,'interpretation_candidates':policy.candidates('interpretation',finishing=False)}
    output['optimizer']={'MO2':optimizer.mo2_probe(module,'mixed_adaptive'),'cross_item_X9':optimizer.x9_probe(module,'mixed_adaptive'),'distinct_item_joint_coverage':optimizer.joint_scope_probe(module,'mixed_adaptive')}
    files={'single':PRIVATE/'miners/01_single_precision/agent.py','multi':PRIVATE/'miners/02_multi_optimizer/agent.py','mixed':CONTROL}
    structures={family:function_structures(path.read_bytes()) for family,path in files.items()}
    output['structure']={'method':'Exact full-function normalized AST equality, functions >=25 AST nodes; identifier/attribute/literal contents removed. This independently specified diagnostic is not Wesley\'s unspecified shingle implementation or a server-acceptance threshold.',
                         'artifacts':{family:identity(path) for family,path in files.items()},'classes':{family:row['classes'] for family,row in structures.items()},'exact_function_matches':{}}
    for left,right in [('single','multi'),('single','mixed'),('multi','mixed')]:
        matches=[]
        for a in structures[left]['functions']:
            for b in structures[right]['functions']:
                if a['normalized_ast']==b['normalized_ast']:
                    matches.append({'left':a['function'],'right':b['function'],'nodes':a['nodes']})
        output['structure']['exact_function_matches'][left+'_'+right]=matches
    registry=json.loads((PRIVATE/'miners/registry.json').read_text())
    output['local_submission_flags']={row['family']:row.get('submitted') for row in registry['entries']}
    output['local_submission_flag_limit']='A local submitted:false field is not evidence that no earlier copy is live on a remote hotkey. No remote submission history was checked.'
    assert output['routing']['M1_local_default']['requests']==[]
    assert output['routing']['M2_unsupported_provider']['requests']==[]
    assert output['routing']['valid_default']['environment_calls']>0
    assert [row['cost_unknown_calls'] for row in output['routing']['M3_accounting']]==[1,1,1,0]
    assert output['routing']['M3_error_with_explicit_zero_receipt']['cost_unknown_calls']==0
    planner_models=[row['model'] for row in output['routing']['M4_actor_400_then_planner']['requests'] if row['shape']=='planner']
    assert planner_models[0]==policy.LIGHT and len(planner_models)>1 and all(model==policy.FALLBACK for model in planner_models[1:])
    assert output['plain']['structured_shopper_without_tool_certificate']['buy'][0] is True
    assert all(path.read_bytes()==before[str(path)] for path in protected)
    output['protected_files_unchanged']=[identity(path) for path in protected]
    print(json.dumps(output,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
