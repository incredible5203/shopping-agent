"""Read-only focused R14 replay with immutable temporary comparison exports.

Original probes, old restore scripts, artifacts and sources are never written.
Only this assessment directory receives stdout/stderr/command records.
"""
from __future__ import annotations
import contextlib
import hashlib
import importlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import traceback

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed'
assert len(sys.argv)>=4
label,engine,script,*arguments=sys.argv[1:]
assert engine in {'x0','x1'} and '/' not in label
assert script in {'t0_price.py','t1_events.py','t_trig.py','t0_desc.py','t0_schema.py','t1_schema.py','t0_rivals.py','t0_events_review.py','t0_events_fair.py','t1_read_loss.py','t0_rich_sweep.py','t1_rich_sweep.py'}
sys.dont_write_bytecode=True
os.environ.update(ORO_PARITY_ARTIFACTS='0',PYTHONDONTWRITEBYTECODE='1')
sys.path[:0]=[str(PROBES),str(ROOT/'tests'),'/tmp/oro-private-test-deps']
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
targets=[ROOT/'implementations/mixed_adaptive'/name for name in ('agent.py','alternate.py')]+[ROOT/'miners/03_mixed_adaptive'/name for name in ('agent.py','agent_v1.py')]
before={str(p.relative_to(ROOT)):sha(p) for p in targets}
command=[sys.executable,*sys.argv]
started=time.time();record={'command':command,'cwd':str(ROOT),'environment':{'ORO_PARITY_ARTIFACTS':'0','PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':os.getenv('PYTHONPATH')},'probe':{'path':str((PROBES/script).relative_to(ROOT)),'sha256':sha(PROBES/script)},'before':before}
with (HERE/(label+'.stdout')).open('x') as out,(HERE/(label+'.stderr')).open('x') as err,contextlib.redirect_stdout(out),contextlib.redirect_stderr(err),tempfile.TemporaryDirectory(prefix='oro-r14-mixed-assessment-') as temporary:
    filename='agent.py' if engine=='x0' else 'agent_v1.py'
    original='miners/03_mixed_adaptive/'+filename
    commit=subprocess.check_output(['git','rev-parse','11fa34d'],cwd=ROOT,text=True).strip()
    raw=subprocess.check_output(['git','show',commit+':'+original],cwd=ROOT)
    export=Path(temporary)/filename;export.write_bytes(raw)
    record['comparison_export']={'commit':commit,'git_path':original,'blob':subprocess.check_output(['git','rev-parse',commit+':'+original],cwd=ROOT,text=True).strip(),'sha256':sha(export),'bytes':len(raw),'temporary_path':str(export),'method':'Immutable git show into new temporary namespace; no original restoration.'}
    status=0
    try:
        helper=importlib.import_module('h0' if engine=='x0' else 'h1')
        (helper.hx0 if engine=='x0' else helper.hx1).VERSIONS['v16' if engine=='x0' else 'v14']=str(export) if engine=='x0' else export
        sys.argv=[str(PROBES/script),*arguments]
        runpy.run_path(str(PROBES/script),run_name='__main__')
    except BaseException:
        traceback.print_exc();status=1
record.update(exit_code=status,elapsed_seconds=time.time()-started,after={str(p.relative_to(ROOT)):sha(p) for p in targets})
record['stable']=record['before']==record['after']
record['outputs']={name:{'path':str((HERE/(label+'.'+name)).relative_to(ROOT)),'sha256':sha(HERE/(label+'.'+name))} for name in ('stdout','stderr')}
with (HERE/(label+'.json')).open('x') as handle:json.dump(record,handle,indent=2);handle.write('\n')
print(json.dumps({'label':label,'exit_code':status,'stable':record['stable'],'elapsed_seconds':record['elapsed_seconds']}))
sys.exit(status)
