"""Finite post-event source gate; authenticate exact input bytes and outcomes."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
targets=['tests/test_mixed_r11_remediation.py',
 'tests/test_mixed_r3_remediation.py::test_matched_suite_money_and_incompatible_unit_control',
 'tests/test_mixed_r8_remediation.py::test_all_published_approvals_complete_directly_or_by_registered_meaning_and_fresh_approval',
 'tests/test_mixed_specialization_common.py::test_fresh_runtime_meaning_proposition_accepts_natural_semantic_answers',
 'tests/test_mixed_specialization_common.py::test_source_bound_money_question_precedes_purchase_approval',
 'tests/test_mixed_specialization_policy.py','tests/test_mixed_alternate_contracts.py',
 'tests/test_mixed_candidate_parity.py']
files=[ROOT/'implementations/mixed_adaptive'/name for name in ['agent.py','alternate.py']]+[ROOT/name for name in sorted({target.split('::')[0] for target in targets})]
def inventory():return {str(p.relative_to(ROOT)):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in files}
before=inventory();(HERE/'post-event-gate-before.json').write_text(json.dumps(before,indent=2)+'\n')
cmd=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider']+targets
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='/tmp/oro-private-test-deps',ORO_PARITY_ARTIFACTS='0')
start=time.monotonic()
with (HERE/'post-event-final.stdout').open('w') as out,(HERE/'post-event-final.stderr').open('w') as err:
 result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=err)
after=inventory();record={'cmd':cmd,'cwd':str(ROOT),'env':{k:env[k] for k in ['PYTHONDONTWRITEBYTECODE','PYTHONPATH','ORO_PARITY_ARTIFACTS']},'exit':result.returncode,'seconds':time.monotonic()-start,'inputs_stable':before==after,'after':after}
(HERE/'post-event-gate-after.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({key:value for key,value in record.items() if key!='after'}),flush=True)
