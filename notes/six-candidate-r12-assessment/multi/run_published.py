"""Read-only replay of inspected R12 scripts; historical paths alone move to NEW controls."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
if len(sys.argv)>1 and sys.argv[1]=='--child':
 source=Path(sys.argv[2]);text=source.read_text()
 # The review's restore_old_agents.sh writes originals. Do not execute it.
 # Preserve script logic while using exact Git bytes in our own new directory.
 text=text.replace(str(ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/own/old')+'/',str(OUT/'controls')+'/')
 text=text.replace("Path(__file__).resolve().parent/'old/agent.py'",repr(str(OUT/'controls/agent.py'))).replace("Path(__file__).resolve().parent/'old/agent_v1.py'",repr(str(OUT/'controls/agent_v1.py')))
 sys.path.insert(0,str(source.parent));os.chdir(source.parent)
 exec(compile(text,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
 raise SystemExit
scripts={
 'effect-entrypoint':'own/e2_message_desc_e2e.py',
 'lower-entrypoint':'fork_a/c4_lower_e2e.py',
 'withdraw-length':'own/w1_withdrawal_length.py',
 'withdraw-maxlength':'own/w3_maxlength.py',
 'binding-pin':'own/p14c_pinned.py',
}
base=ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-multi';records=[]
for label,relative in scripts.items():
 p=base/relative;command=[sys.executable,'-B',str(Path(__file__).resolve()),'--child',str(p)]
 env=dict(os.environ,PYTHONPATH='/tmp/oro-private-test-deps',PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0',ORO_PRIVATE_ROOT=str(ROOT))
 start=time.monotonic()
 with (OUT/(label+'.stdout')).open('wb') as stdout,(OUT/(label+'.stderr')).open('wb') as stderr:
  result=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,timeout=90)
 row={'label':label,'script':str(p.relative_to(ROOT)),'script_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'command':command,'cwd':str(p.parent),'returncode':result.returncode,'seconds':time.monotonic()-start,'adaptation':'Only historical source paths remapped to exact 7a65782 Git bytes in NEW controls; original script untouched.'}
 records.append(row);print(label,result.returncode,flush=True)
(OUT/'published-commands.json').write_text(json.dumps(records,indent=2)+'\n')
