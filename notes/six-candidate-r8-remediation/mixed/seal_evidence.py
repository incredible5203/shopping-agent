"""Seal completed MIXED source validation without modifying historical evidence."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
INDEX=OUT/'evidence-index.json';NOTE=OUT.parent/'mixed.md'
assert not INDEX.exists()
def read(name):return json.loads((OUT/name).read_text())
def bind(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
gate=read('source-final-v5.result.json')
assert gate['exit_code']==0 and gate['inputs_stable'] and gate['counts']=={'tests':2695,'failures':0,'errors':0,'skipped':0},gate['counts']
sources=[bind(ROOT/'implementations/mixed_adaptive'/filename) for filename in ('agent.py','alternate.py')]
assert sources==gate['before'][:2]==gate['after'][:2]
for label,count in [('recovery-final-v6',50),('completion-final-v6',44),('natural-final-v6',42)]:
 data=read(label+'.json');assert data['episode_count']==count and data['inputs_stable']
 assert data['inputs_before'][:2]==data['inputs_after'][:2]==sources
previous=read('previous-failures-sealed.result.json');assert previous['exit_code']==0 and previous['inputs_stable'] and previous['counts']=={'tests':126,'failures':0,'errors':0,'skipped':0}
assert previous['before'][:2]==previous['after'][:2]==sources
preserved=read('preservation-final-v4.json');assert preserved['historical_records_unchanged'] and preserved['unchanged_records']==5971 and preserved['original_records']==5976
for policy,source in zip(preserved['model_policy'],sources):assert policy['model_policy_ast_unchanged'] and policy['sha256']==source['sha256'] and policy['utf8_bytes']==source['bytes']<900000
text=NOTE.read_text();old='Final complete source-gate outcome will be added after the frozen run finishes.'
assert old in text
text=text.replace(old,'The final frozen-input gate passes **2,695 tests**, with zero failures, errors\nor skips and stable source/test inputs. See the [invocation](mixed/source-final-v5.invocation.json),\n[result and hashes](mixed/source-final-v5.result.json), [JUnit](mixed/source-final-v5.xml)\nand [raw output](mixed/source-final-v5.out). The runner took '+str(gate['duration_seconds'])+' seconds.',1)
old='''The final evidence index
will bind the frozen source, tests, documentation, helper scripts, raw outputs
and result records without rewriting earlier evidence.'''
new='''The [final evidence index](mixed/evidence-index.json)
binds the frozen source, tests, documentation, helper scripts, raw outputs and
result records without rewriting earlier evidence. Stable detailed witnesses:
[recovery](mixed/recovery-final-v6.json),
[completion](mixed/completion-final-v6.json),
[natural corrections](mixed/natural-final-v6.json), and
[preservation/model ASTs](mixed/preservation-final-v4.json).'''
assert old in text;text=text.replace(old,new,1);NOTE.write_text(text)
extra=[NOTE,ROOT/'implementations/mixed_adaptive/agent.py',ROOT/'implementations/mixed_adaptive/alternate.py',ROOT/'implementations/mixed_adaptive/README.md',ROOT/'implementations/mixed_adaptive/ALTERNATE.md',ROOT/'tests/test_mixed_r8_remediation.py',ROOT/'tests/test_mixed_alternate_contracts.py']
paths=sorted(set([path for path in OUT.rglob('*') if path.is_file() and path!=INDEX]+extra))
files=[bind(path) for path in paths]
record={'schema':'oro.mixed.r8.source-evidence.v1','scope':'Private MIXED independent source controllers; root integration owns committed-input builds and generated-artifact gates. All R10-R14 material is published development data.','sources':sources,'source_gate':{'result':'notes/six-candidate-r8-remediation/mixed/source-final-v5.result.json','counts':gate['counts'],'inputs_stable':True},'corroborating_evidence':{'unchanged_previously_failed_nodes':126,'retained_recovery_episodes':26,'new_registered_role_traces':24,'completion_episodes':44,'natural_correction_episodes':42,'historical_records_unchanged':5971,'original_records':5976,'authorized_current_edits':5,'inference_model_policy_ast_unchanged':True},'limits':['Finite source productions can conservatively leave unsupported language unresolved; no universal semantic claim.','Scripted actual entrypoint fixtures are not paid-model accuracy, measured race performance, or server acceptance evidence.','No currency conversion, live/practice race, registration, submission or paid inference was performed.'],'index_binding':'The integration Git commit binds this index; it intentionally excludes itself.','file_count':len(files),'files':files}
with INDEX.open('x') as out:json.dump(record,out,indent=2);out.write('\n')
assert all(bind(ROOT/row['path'])==row for row in files)
print(json.dumps({'files':len(files),'source_tests':2695,'inputs_stable':True,'index':bind(INDEX)}))
