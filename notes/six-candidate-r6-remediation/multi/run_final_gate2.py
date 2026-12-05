"""Run and bind the final R6 MULTI source-only family/parity gate."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent

def identity(path):
 raw=path.read_bytes();return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def main():
 selected=sorted((R/'tests').glob('test_multi*.py'))+[R/'tests/test_specialist_candidate_parity.py']
 inputs=set(selected)|{R/'implementations/multi_optimizer/agent.py',R/'implementations/multi_optimizer/alternate.py',R/'tests/test_independent_family_contracts.py'}
 for folder in ['round7-5447b8e/multi','round10-06c1461','round11-bc55fe9','round12-6a2e845']:
  inputs.update((R/'notes/review-evidence/wesley-probes'/folder).rglob('*.py'))
 def snapshot():return {str(p.relative_to(R)):identity(p) for p in sorted(inputs)}
 before=snapshot();(H/'final-gate2-before.json').write_text(json.dumps(before,indent=2)+'\n')
 environment={'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps','ORO_PARITY_ARTIFACTS':'0'}
 env={**os.environ,**environment}
 command=[sys.executable,'-m','pytest','-q',*[str(p.relative_to(R)) for p in selected],'-k','not single_precision','--tb=short','--junitxml='+str(H/'final-family-source2.xml'),'-o','junit_family=legacy']
 start=time.monotonic()
 with (H/'final-family-source2.out').open('wb') as stdout:
  run=subprocess.run(command,cwd=R,env=env,stdout=stdout,stderr=subprocess.STDOUT)
 elapsed=time.monotonic()-start;after=snapshot()
 (H/'final-gate2-after.json').write_text(json.dumps(after,indent=2)+'\n')
 result={'scope':'Offline source-only actual-entrypoint family/parity gate; no builds or paid inference','baseline':'cdfa78b','command':command,'environment':environment,'inputs_before':before,'inputs_after':after,'stable_inputs':before==after,'returncode':run.returncode,'seconds':elapsed,'stdout':{'path':str((H/'final-family-source2.out').relative_to(R)),**identity(H/'final-family-source2.out')},'junit':{'path':str((H/'final-family-source2.xml').relative_to(R)),**identity(H/'final-family-source2.xml')}}
 root=ET.parse(H/'final-family-source2.xml').getroot();suites=list(root.iter('testsuite'));cases=list(root.iter('testcase'))
 result['counts']={key:sum(int(s.get(key,0)) for s in suites) for key in ['tests','failures','errors','skipped']}
 result['counts']['new_r6']=sum(c.get('classname','').endswith('test_multi_r6_remediation') for c in cases)
 result['counts']['historical']=result['counts']['tests']-result['counts']['new_r6']
 (H/'final-family-source2.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({key:result[key] for key in ['stable_inputs','returncode','counts','seconds','stdout','junit']},indent=2))
 if not result['stable_inputs'] or run.returncode:raise SystemExit(1)
if __name__=='__main__':main()
