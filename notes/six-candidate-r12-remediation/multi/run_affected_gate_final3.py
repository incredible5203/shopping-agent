"""Final stable source gate after grammatical article coverage repair."""
import hashlib,json,os,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent
names=['test_multi_r12_remediation.py','test_multi_r12_interfaces.py','test_multi_alternate_contracts.py','test_multi_r2_remediation.py','test_multi_r3_remediation.py','test_multi_r6_remediation.py','test_multi_r8_remediation.py','test_multi_r11_remediation.py','test_multi_specialization_common.py','test_multi_r11_remediation_interfaces.py','test_multi_specialization_policy.py','test_specialist_candidate_parity.py']
files=[ROOT/'tests'/name for name in names]
sources=[ROOT/'implementations/multi_optimizer/agent.py',ROOT/'implementations/multi_optimizer/alternate.py']
inputs=sources+sorted(ROOT.glob('tests/test_multi*.py'))+[ROOT/'tests/test_specialist_candidate_parity.py']+sorted(OUT.glob('*.py'))
def digest():return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
before=digest();command=[sys.executable,'-B','-m','pytest','-q',*[str(p.relative_to(ROOT)) for p in files],'--junitxml='+str(OUT/'affected-source-final-3.xml')]
env=dict(os.environ,PYTHONPATH='/tmp/oro-private-test-deps',PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0')
start=time.monotonic()
with (OUT/'affected-source-final-3.stdout').open('wb') as stdout,(OUT/'affected-source-final-3.stderr').open('wb') as stderr:
 result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
after=digest();record={'cwd':str(ROOT),'command':command,'environment':{k:env[k] for k in ['PYTHONPATH','PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS']},'before':before,'after':after,'stable':before==after,'returncode':result.returncode,'seconds':time.monotonic()-start,'scope':'affected source contracts, all new MULTI R12 tests, all 25 native specialization cases, specialist parity; not a full-family/artifact result'}
(OUT/'affected-source-final-3.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['command','before','after']},indent=2),flush=True)
raise SystemExit(result.returncode if before==after else 2)
