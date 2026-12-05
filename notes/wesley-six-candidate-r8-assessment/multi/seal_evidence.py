"""Validate and bind the completed MULTI assessment without changing old files."""
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
DOC=OUT.parent/'multi.md'
INDEX=OUT/'evidence-index.json'
assert not INDEX.exists()

def bound(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

checks=[]
for path in sorted(OUT.glob('*-invocation.json')):
    data=json.loads(path.read_text())
    for row in data.get('inputs',[]):
        assert bound(ROOT/row['path'])==row,(path,row['path'])
    checks.append({'invocation':bound(path),'bound_inputs_current':True})
for path in OUT.glob('*.json'):
    json.loads(path.read_text())
for path in OUT.glob('*.py'):
    ast.parse(path.read_text())
for href in re.findall(r'\]\(([^)]+)\)',DOC.read_text()):
    if '://' in href:continue
    target=(DOC.parent/href.split('#')[0]).resolve()
    assert target.exists() or target==INDEX,(href,target)
for file in ['agent.py','alternate.py']:
    source=ROOT/'implementations/multi_optimizer'/file
    artifact=ROOT/'miners/02_multi_optimizer'/('agent.py' if file=='agent.py' else 'agent_v1.py')
    assert source.read_bytes()==artifact.read_bytes()
statuses={
    'source-published':{'session_id':78881,'exit_code':0},
    'source-recovery':{'session_id':77639,'exit_code':0},
    'source-controls-first':{'session_id':72954,'exit_code':1,'reason':'assessment serializer output-label shadow; all raw episodes retained'},
    'artifact-published':{'session_id':14896,'exit_code':0},
    'artifact-recovery':{'session_id':32088,'exit_code':0},
    'artifact-controls-first':{'session_id':90048,'exit_code':1,'reason':'assessment serializer output-label shadow; all raw episodes retained'},
    'source-controls-v2':{'session_id':70541,'exit_code':0},
    'artifact-controls-v2':{'session_id':68425,'exit_code':0},
    'focused-first':{'session_id':74794,'exit_code':1,'reason':'assessment serializer tuple dictionary keys; raw partial preserved'},
    'focused-v2':{'session_id':22152,'exit_code':0},
    'preference-refusal-source-and-artifact':{'session_id':79959,'exit_code':0},
}
with (OUT/'terminal-status.json').open('x') as stream:json.dump(statuses,stream,indent=2)
report={'status':'assessment_complete_no_miner_changes','scope':'new MULTI evidence and family document; root recorder authenticates every original repository path','files':[bound(path) for path in sorted(OUT.iterdir()) if path.is_file()]+[bound(DOC)],'input_checks':checks,'diagnostic_episodes':996,'unchanged_contract_tests_passed':16,'published_artifact_result_objects_equal':True,'source_artifact_results_equal_except_mode':True,'failed_recorder_attempts_preserved':3,'partial_json_record':'focused-results.json.partial','limitations':['scripted synthetic evidence, not race scoring','prior v9 outputs compared read-only, no historical miner execution','full suite not repeated','index excludes itself; final Git commit binds it']}
with INDEX.open('x') as stream:json.dump(report,stream,indent=2)
print(json.dumps({'files':len(report['files']),'input_checks':len(checks),'sealed':True}))
