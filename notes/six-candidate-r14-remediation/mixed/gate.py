"""Create-once source-bound local gate; no generated or historical writes."""
from __future__ import annotations
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
label,*arguments=sys.argv[1:]
assert label and '/' not in label and arguments
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
files=[ROOT/'implementations/mixed_adaptive'/name for name in ('agent.py','alternate.py')]
files+=sorted((ROOT/'tests').glob('test*mixed*.py'))
files+=sorted(HERE.glob('*.py'))
files=list(dict.fromkeys(files))
def inventory():return {str(p.relative_to(ROOT)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in files}
environment={**os.environ,'ORO_PARITY_ARTIFACTS':'0','PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps'}
command=[sys.executable,'-m','pytest',*arguments]
record={'command':command,'cwd':str(ROOT),'environment':{key:environment[key] for key in ('ORO_PARITY_ARTIFACTS','PYTHONDONTWRITEBYTECODE','PYTHONPATH')},'before':inventory()}
with (HERE/(label+'-before.json')).open('x') as out:json.dump(record,out,indent=2);out.write('\n')
started=time.monotonic()
with (HERE/(label+'.stdout')).open('x') as out,(HERE/(label+'.stderr')).open('x') as err:
    result=subprocess.run(command,cwd=ROOT,env=environment,stdout=out,stderr=err,timeout=1800)
record.update(exit_code=result.returncode,elapsed_seconds=time.monotonic()-started,after=inventory())
record['stable']=record['before']==record['after']
record['outputs']={name:{'path':label+'.'+name,'sha256':sha(HERE/(label+'.'+name))} for name in ('stdout','stderr')}
with (HERE/(label+'.json')).open('x') as out:json.dump(record,out,indent=2);out.write('\n')
print(json.dumps({'label':label,'exit_code':result.returncode,'stable':record['stable'],'elapsed_seconds':record['elapsed_seconds']}))
sys.exit(result.returncode)
