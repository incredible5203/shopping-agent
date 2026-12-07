import os, subprocess, sys, json, concurrent.futures as cf, time
K='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-multi'
A='/work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/multi'
OUT='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/rerun16'
jobs=[('live','p1_dining.py',[], 'p1_dining'),('live','p2_nopref.py',[],'p2_nopref'),('live','p4_followups.py',[],'p4')]
for m in ['best','trolley','plain','false','trolley_nomode']: jobs.append(('live','p3_sweep30.py',[m],'p3_'+m))
for g,o in [('g1_conditionals.py','g1'),('g2_objectives.py','g2'),('g3_preposed_desc.py','g3'),('g5_explain_money.py','g5')]: jobs.append(('gates',g,[],o))
for g in ['p02_hidden_multi','p03_tool_surfaces','p05_hidden_answers']: jobs.append((A,g+'.py',[],'anthony_'+g))
env=dict(os.environ,PYTHONPATH='/tmp/oro-private-test-deps',PYTHONDONTWRITEBYTECODE='1')
def run(j):
    d,f,args,o=j; d=d if d.startswith('/') else os.path.join(K,d); t=time.time()
    try:
        p=subprocess.run([sys.executable,f,*args],cwd=d,env=env,capture_output=True,text=True,timeout=3000); code,out,err=p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as e: code,out,err='timeout',(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or ''),''
    open(f'{OUT}/{o}.out','w').write(out); open(f'{OUT}/{o}.err','w').write(err)
    return o,code,round(time.time()-t)
with cf.ThreadPoolExecutor(8) as ex: res=list(ex.map(run,jobs))
json.dump(res,open(f'{OUT}/codes.json','w'),indent=1); print(res)
