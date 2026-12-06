"""Create-once local source gate with exact command and stable input binding."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];DIR=Path(__file__).resolve().parent
label=sys.argv[1];selection=sys.argv[2:]
assert label and '/' not in label
paths={*ROOT.glob('implementations/mixed_adaptive/*.py'),*ROOT.glob('tests/test_mixed*.py'),*ROOT.glob('tests/test_six_candidate_r13_mixed*.py'),*DIR.glob('*.py')}
def hashes():return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
command=[sys.executable,'-m','pytest','-q',*selection];before=hashes();started=time.time()
with (DIR/(label+'.start.json')).open('x') as start:json.dump({'command':command,'before':before},start,indent=2);start.write('\n')
env={**os.environ,'ORO_PARITY_ARTIFACTS':'0','PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps'}
with (DIR/(label+'.stdout')).open('x') as out,(DIR/(label+'.stderr')).open('x') as err:
 try:status=subprocess.run(command,cwd=ROOT,env=env,stdout=out,stderr=err).returncode
 except KeyboardInterrupt:status=130
after=hashes();record={'command':command,'environment':{k:env[k] for k in ['ORO_PARITY_ARTIFACTS','PYTHONDONTWRITEBYTECODE','PYTHONPATH']},'exit_code':status,'elapsed_seconds':time.time()-started,'before':before,'after':after,'stable':before==after}
with (DIR/(label+'.json')).open('x') as handle:json.dump(record,handle,indent=2);handle.write('\n')
print(json.dumps({'label':label,'exit_code':status,'stable':before==after,'seconds':record['elapsed_seconds']}),flush=True)
sys.exit(status)
