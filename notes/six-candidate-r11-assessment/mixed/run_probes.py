"""Offline replay of inspected published probes; writes only NEW family evidence."""
import concurrent.futures,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
K=ROOT/'notes/review-evidence/kevin-probes/r11-7a65782'
W=ROOT/'notes/review-evidence/wesley-probes/round17-7a65782/mixed'
jobs=[(f'kevin-x0-{n}',K/'X0'/f'{n}.py') for n in ['exp_crash','exp_tf6','exp_tf5_cov','exp_nomsg','exp_msgmeta','exp_msgerr2','exp_desc','exp_strict','exp_roles','exp_time']]
jobs += [(f'kevin-x1-{n}',K/'X1'/f'{n}.py') for n in ['s1_tf6_baseline','s1b_empty_query','s2_objective','s3_membership','s3c_pending','s3d_oneword','s5_goal_echo','s6_price_event','s6b_stockout_no_event','s7_setup_swallow','s8_pattern_crash','s9_around','s10_compile_all_or_nothing','s11_interpretation_pending','s4_prompt_size','s4b_cpu']]
jobs += [(f'wesley-{n}',W/f'{n}.py') for n in ['r17_x1_heldout_current','r17_x2_dishonest_labels','r17_x3_recovery','r17_x4_nominal_variants','r17_x5_money_recovery']]
def run(job):
 name,path=job; cmd=[sys.executable,str(path)]; env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='/tmp/oro-private-test-deps',ORO_PARITY_ARTIFACTS='0')
 for key in ['PROBE_RESULTS_DIR','MIXED_TARGET_DIR','MEANING_RECORD','RECOVERY_ROUND']:env.pop(key,None)
 start=time.time(); timed_out=False
 with (HERE/f'{name}.stdout').open('w') as out,(HERE/f'{name}.stderr').open('w') as err:
  try:p=subprocess.run(cmd,cwd=path.parent,env=env,stdout=out,stderr=err,timeout=240); code=p.returncode
  except subprocess.TimeoutExpired:code=None;timed_out=True
 result={'name':name,'cmd':cmd,'cwd':str(path.parent),'env':{'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':'/tmp/oro-private-test-deps','ORO_PARITY_ARTIFACTS':'0'},'seconds':time.time()-start,'exit':code,'timed_out':timed_out,'script_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 print(name,code,'timeout' if timed_out else '',round(result['seconds'],2),flush=True);return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,jobs))
(HERE/'commands.json').write_text(json.dumps(results,indent=2)+'\n')
