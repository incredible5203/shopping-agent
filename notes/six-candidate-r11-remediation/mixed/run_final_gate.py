"""One stable source-family gate, with exact owned/test input hashes."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
files=[ROOT/'implementations/mixed_adaptive'/n for n in ['agent.py','alternate.py']]+sorted((ROOT/'tests').glob('test_mixed*.py'))
def hashes():return {str(p.relative_to(ROOT)):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in files}
before=hashes();(HERE/'final-gate-before.json').write_text(json.dumps(before,indent=2)+'\n')
cmd=[sys.executable,'-m','pytest','-q','-p','no:cacheprovider']+[str(p.relative_to(ROOT)) for p in files if p.parent.name=='tests']
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='/tmp/oro-private-test-deps',ORO_PARITY_ARTIFACTS='0')
start=time.monotonic()
with (HERE/'final-family.stdout').open('w') as out,(HERE/'final-family.stderr').open('w') as err:result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=out,stderr=err)
after=hashes();record={'cmd':cmd,'cwd':str(ROOT),'env':{k:env[k] for k in ['PYTHONDONTWRITEBYTECODE','PYTHONPATH','ORO_PARITY_ARTIFACTS']},'exit':result.returncode,'seconds':time.monotonic()-start,'inputs_stable':before==after,'after':after}
(HERE/'final-gate-after.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='after'}),flush=True)
