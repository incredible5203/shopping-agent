"""Run one new-path MIXED source gate and bind the actual immutable inputs."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
label=sys.argv[1]
tests=sorted((ROOT/'tests').glob('test_mixed_*.py'))
inputs=[ROOT/'implementations/mixed_adaptive/agent.py',ROOT/'implementations/mixed_adaptive/alternate.py',*tests,ROOT/'tests/test_mining_runtime.py',Path(__file__)]
def row(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
def save(path,data):
 with path.open('x') as out:json.dump(data,out,indent=2);out.write('\n')
cmd=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider',*[str(p.relative_to(ROOT)) for p in tests],'--junitxml='+str(OUT/(label+'.xml'))]
env={**os.environ,'ORO_PARITY_ARTIFACTS':'0','PYTHONPATH':'/tmp/oro-private-test-deps','PYTHONDONTWRITEBYTECODE':'1'}
before=[row(p) for p in inputs];save(OUT/(label+'.invocation.json'),{'command':cmd,'environment':{key:env[key] for key in ('ORO_PARITY_ARTIFACTS','PYTHONPATH','PYTHONDONTWRITEBYTECODE')},'inputs':before})
started=time.monotonic()
with (OUT/(label+'.out')).open('x') as stdout,(OUT/(label+'.err')).open('x') as stderr:
 result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
after=[row(p) for p in inputs]
suites=ET.parse(OUT/(label+'.xml')).getroot();counts={key:sum(int(suite.get(key,'0')) for suite in suites.iter('testsuite')) for key in ('tests','failures','errors','skipped')}
record={'exit_code':result.returncode,'duration_seconds':round(time.monotonic()-started,3),'inputs_stable':before==after,'before':before,'after':after,'counts':counts,'outputs':[row(OUT/(label+ext)) for ext in ('.xml','.out','.err')]}
save(OUT/(label+'.result.json'),record);print(json.dumps(record))
raise SystemExit(result.returncode or (0 if before==after else 2))
