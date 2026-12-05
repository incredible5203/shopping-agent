"""Run and bind the final offline MIXED source gate; refuse evidence overwrite."""
from pathlib import Path
import ast,hashlib,json,os,subprocess,sys,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent
S=['implementations/mixed_adaptive/agent.py','implementations/mixed_adaptive/alternate.py']
T=['tests/test_mixed_r6_remediation.py','tests/test_mixed_r5_remediation.py','tests/test_mixed_r4_remediation.py','tests/test_mixed_r3_remediation.py','tests/test_mixed_candidate_parity.py','tests/test_mixed_six_remediation.py','tests/test_mixed_r2_remediation.py','tests/test_mixed_v2_remediation.py','tests/test_mixed_semantic_update.py','tests/test_mixed_alternate_contracts.py','tests/test_mixed_round4_remediation.py','tests/test_r3_recorded_tf6.py']
def identity(p):
 b=p.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def policy(b):
 n=next(n for n in ast.parse(b).body if isinstance(n,ast.ClassDef) and n.name=='InferenceModelPolicy')
 return hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()
before={name:identity(R/name) for name in S+T}
policies={}
for name in S:
 old=policy(subprocess.check_output(['git','show','cdfa78b:'+name],cwd=R));new=policy((R/name).read_bytes())
 policies[name]={'baseline':old,'current':new,'unchanged':old==new}
 assert old==new
 assert before[name]['bytes']<900000
for suffix in ['out','xml','json']:
 assert not (H/('final-v2-family-source.'+suffix)).exists()
(H/'final-v2-before.json').write_text(json.dumps({'inputs':before,'policy_ast':policies},indent=2)+'\n')
argv=[sys.executable,'-m','pytest','-q',*T,'-k','mixed','--tb=short','--junitxml='+str(H/'final-v2-family-source.xml'),'-o','junit_family=legacy']
env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='/tmp/oro-private-test-deps',ORO_PARITY_ARTIFACTS='0')
with (H/'final-v2-family-source.out').open('wb') as stdout:
 completed=subprocess.run(argv,cwd=R,env=env,stdout=stdout,stderr=subprocess.STDOUT)
after={name:identity(R/name) for name in before}
result={'baseline':'cdfa78b','command':argv,'environment':{key:env[key] for key in ['PYTHONDONTWRITEBYTECODE','PYTHONPATH','ORO_PARITY_ARTIFACTS']},'inputs_before':before,'inputs_after':after,'stable_inputs':before==after,'policy_ast':policies,'returncode':completed.returncode,'stdout':identity(H/'final-v2-family-source.out'),'junit':identity(H/'final-v2-family-source.xml'),'runner':identity(Path(__file__))}
result['suites']=[dict(s.attrib) for s in ET.parse(H/'final-v2-family-source.xml').getroot().iter('testsuite')]
(H/'final-v2-family-source.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2));assert before==after
sys.exit(completed.returncode)
