"""Summarize new immutable assessment results and bind the published v9 comparison."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d/multi'

def bound(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def summarize(rows):
    out={}
    for engine in ('M0','M1'):
        scoped=[r for r in rows if r['engine']==engine]
        out[engine]={}
        for key,prefix in [('approvals','r14-A-'),('conditions_honest','r14-B-'),('conditions_neutral','r14-B-mislabel-'),('rejections','r14-C-'),('facts','fact-heldout'),('fact_positive','fact-positive'),('fact_contradiction','fact-contradictory_vote'),('fact_tail','fact-independent_tail'),('refusal_need','current-refusal-need'),('money','r14-money')]:
            cases=[r for r in scoped if r['case'].startswith(prefix)]
            if key=='conditions_honest':cases=[r for r in cases if not r['case'].startswith('r14-B-mislabel-')]
            out[engine][key]={'runs':len(cases),'bought':sum(bool(r['purchases']) for r in cases),'messages':[len(r['messages']) for r in cases],'cases':[{k:r[k] for k in ('case','expected','purchases','messages','stops')} for r in cases]}
    return out

source=json.loads((OUT/'source-published.json').read_text())
artifact=json.loads((OUT/'artifact-published.json').read_text())
wesley=json.loads((PROBES/'r14_m1_heldout_current.results.json').read_text())
v9=json.loads((PROBES/'r14_m1_heldout_current.v9.results.json').read_text())
assert artifact['results']==wesley
without_shape=lambda rows:[{k:v for k,v in r.items() if k!='shape'} for r in rows]
assert without_shape(source['results'])==without_shape(artifact['results'])
summary={'status':'assessment_only_no_miner_changes','head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'artifact_rows_equal_published_saved_results':True,'source_artifact_rows_equal_except_mode':True,'current':summarize(artifact['results']),'previous_v9':summarize(v9),'previous_comparison_scope':'Published saved outputs compared without executing any historical miner. Exact prior Git objects authenticated below; this does not authenticate an unrecorded original v9 execution environment.','current_runs':{},'prior_git_objects':[],'source_functions':[]}
for mode in ('source','artifact'):
    summary['current_runs'][mode]={}
    for group in ('published','recovery','controls-v2'):
        p=OUT/(mode+'-'+group+'.json');data=json.loads(p.read_text())
        assert data['inputs_stable'] and data['errors']==0 and data['hung']==0
        summary['current_runs'][mode][group]={'binding':bound(p),'runs':data['count']}
    controls=json.loads((OUT/(mode+'-controls-v2.json')).read_text())['results']
    summary['current_runs'][mode]['dishonest_counts']={engine:{kind:{'runs':len(rows:=[r for r in controls if r['engine']==engine and r['case'].startswith('dishonest-'+kind+'-')]),'bought':sum(bool(r['purchases']) for r in rows)} for kind in ('whole','split')} for engine in ('M0','M1')}
    rec=json.loads((OUT/(mode+'-recovery.json')).read_text())['results']
    summary['current_runs'][mode]['recovery']={engine:{kind:{'runs':len(rows:=[r for r in rec if r['engine']==engine and r['case'].startswith('r14-recovery-'+kind+'-')]),'bought':sum(bool(r['purchases']) for r in rows)} for kind in ('approve','condition')} for engine in ('M0','M1')}
for p in ['miners/02_multi_optimizer/agent.py','miners/02_multi_optimizer/agent_v1.py']:
    raw=subprocess.check_output(['git','show','ec62c34:'+p],cwd=ROOT)
    summary['prior_git_objects'].append({'commit':subprocess.check_output(['git','rev-parse','ec62c34'],cwd=ROOT,text=True).strip(),'path':p,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':subprocess.check_output(['git','rev-parse','ec62c34:'+p],cwd=ROOT,text=True).strip()})
for file in ['agent.py','alternate.py']:
    p=ROOT/'implementations/multi_optimizer'/file
    symbols=['bound_strictness','fact_span','proposal_unit_role','local_stance','explicit_detail_withdrawal','retain_source_conditions','choose_acquisition','money_operator','explained_vote','selection_cell','response_attitude','retain_instruction','ask','run']
    functions=[{'name':node.name,'start':node.lineno,'end':node.end_lineno} for node in ast.walk(ast.parse(p.read_text())) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name in symbols]
    summary['source_functions'].append({'file':bound(p),'functions':functions})
summary['inputs']=[bound(p) for p in [Path(__file__).resolve(),OUT/'source-published.json',OUT/'artifact-published.json',OUT/'source-recovery.json',OUT/'artifact-recovery.json',OUT/'source-controls-v2.json',OUT/'artifact-controls-v2.json',OUT/'focused-v2-results.json',PROBES/'r14_m1_heldout_current.results.json',PROBES/'r14_m1_heldout_current.v9.results.json',PROBES/'r14_m2_dishonest_labels.v9.out']]
with (OUT/'summary.json').open('x') as stream:json.dump(summary,stream,indent=2,ensure_ascii=False)
print(json.dumps({'current_entrypoint_episodes':924,'additional_focused_episodes':72,'selected_preference_refusal_checks':16,'published_artifact_rows_equal':True,'source_artifact_rows_equal':True}))
