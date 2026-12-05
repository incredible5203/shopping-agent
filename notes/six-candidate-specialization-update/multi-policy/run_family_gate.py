"""Run the protected MULTI family gate with stable owned-source bindings."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
NAMES=[ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py')]
NAMES+=sorted((ROOT/'tests').glob('test_multi*.py'))
NAMES+=[ROOT/'tests'/name for name in ('test_specialist_candidate_parity.py','test_independent_family_contracts.py','round4_cart_world.py')]
NAMES+=[Path(__file__).resolve()]
def bindings():return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in NAMES}
label=sys.argv[1];assert label.replace('-','').isalnum()
paths=[HERE/(label+suffix) for suffix in ('.out','.err','.json')]
if any(p.exists() for p in paths):raise SystemExit('Refusing to overwrite family gate evidence')
command=[sys.executable,'-m','pytest','-q',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests').glob('test_multi*.py'))],'tests/test_specialist_candidate_parity.py','--tb=short']
record={'command':command,'cwd':str(ROOT),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'environment':{k:os.getenv(k) for k in ('ORO_PARITY_ARTIFACTS','PYTHONPATH','PYTHONDONTWRITEBYTECODE')},'before':bindings()}
start=time.monotonic()
with paths[0].open('xb') as out,paths[1].open('xb') as err:result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err)
record.update(after=bindings(),returncode=result.returncode,seconds=time.monotonic()-start,stdout_sha256=hashlib.sha256(paths[0].read_bytes()).hexdigest(),stderr_sha256=hashlib.sha256(paths[1].read_bytes()).hexdigest())
record['inputs_stable']=record['before']==record['after'];paths[2].write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'returncode':result.returncode,'inputs_stable':record['inputs_stable'],'seconds':record['seconds']}))
raise SystemExit(result.returncode or int(not record['inputs_stable']))
