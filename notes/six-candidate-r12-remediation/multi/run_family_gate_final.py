"""One stable source-family gate. Uses no paid or live calls."""
import ast,hashlib,json,os,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=pathlib.Path(__file__).resolve().parent
files=sorted(ROOT.glob('tests/test_multi*.py'))+[ROOT/'tests/test_specialist_candidate_parity.py']
sources=[ROOT/'implementations/multi_optimizer/agent.py',ROOT/'implementations/multi_optimizer/alternate.py']
inputs=sources+files+[pathlib.Path(__file__).resolve()]
def digest():return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
before=digest();command=[sys.executable,'-B','-m','pytest','-q',*[str(p.relative_to(ROOT)) for p in files],'--junitxml='+str(OUT/'family-source-final.xml')]
env=dict(os.environ,PYTHONPATH='/tmp/oro-private-test-deps',PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0')
start=time.monotonic()
with (OUT/'family-source-final.stdout').open('wb') as stdout,(OUT/'family-source-final.stderr').open('wb') as stderr:
 result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
after=digest();record={'cwd':str(ROOT),'command':command,'environment':{k:env[k] for k in ['PYTHONPATH','PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS']},'before':before,'after':after,'stable':before==after,'returncode':result.returncode,'seconds':time.monotonic()-start}
(OUT/'family-source-final.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['command','before','after']},indent=2),flush=True)
raise SystemExit(result.returncode if before==after else 2)
