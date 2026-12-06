"""Focused read-only historical development replay on canonical Git controls."""
from __future__ import annotations
import contextlib,hashlib,importlib,json,os,runpy,subprocess,sys,tempfile,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed'
label,engine,script,*arguments=sys.argv[1:]
assert engine in {'x0','x1'} and '/' not in label
assert script in {'t0_price.py','t1_events.py','t_trig.py','t0_desc.py','t0_schema.py','t1_schema.py','t0_rivals.py','t0_events_review.py','t1_read_loss.py'}
sys.dont_write_bytecode=True;sys.path[:0]=[str(PROBES),str(ROOT/'tests'),'/tmp/oro-private-test-deps']
os.environ.update(ORO_PARITY_ARTIFACTS='0',PYTHONDONTWRITEBYTECODE='1')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
targets=[ROOT/'implementations/mixed_adaptive'/name for name in ('agent.py','alternate.py')]+[ROOT/'miners/03_mixed_adaptive'/name for name in ('agent.py','agent_v1.py')]
before={str(p.relative_to(ROOT)):sha(p) for p in targets}
record={'command':[sys.executable,*sys.argv],'cwd':str(ROOT),'environment':{key:os.getenv(key) for key in ('ORO_PARITY_ARTIFACTS','PYTHONDONTWRITEBYTECODE','PYTHONPATH')},'probe':{'path':str((PROBES/script).relative_to(ROOT)),'sha256':sha(PROBES/script)},'before':before}
start=time.monotonic();status=0
with (HERE/(label+'.stdout')).open('x') as out,(HERE/(label+'.stderr')).open('x') as err,contextlib.redirect_stdout(out),contextlib.redirect_stderr(err),tempfile.TemporaryDirectory(prefix='oro-r14-mixed-replay-') as temporary:
    filename='agent.py' if engine=='x0' else 'agent_v1.py';source='implementations/mixed_adaptive/'+('agent.py' if engine=='x0' else 'alternate.py')
    commit=subprocess.check_output(['git','rev-parse','a6615fa'],cwd=ROOT,text=True).strip()
    raw=subprocess.check_output(['git','show',commit+':'+source],cwd=ROOT)
    control=Path(temporary)/'control'/filename;control.parent.mkdir();control.write_bytes(raw)
    current=Path(temporary)/'current'/filename;current.parent.mkdir();current.write_bytes((ROOT/source).read_bytes())
    record['canonical_exports']={'control':{'commit':commit,'path':source,'sha256':sha(control),'bytes':len(raw)},'new':{'path':source,'sha256':sha(current),'bytes':current.stat().st_size},'note':'Legacy printed v16/v14 aliases, if a script hardcodes them, refer to this actual a661 control (X0v17/X1v15), not those old identities.'}
    try:
        helper=importlib.import_module('h0' if engine=='x0' else 'h1');native=helper.hx0 if engine=='x0' else helper.hx1
        native.VERSIONS.update(new=str(current) if engine=='x0' else current,control=str(control) if engine=='x0' else control)
        native.VERSIONS['v16' if engine=='x0' else 'v14']=str(control) if engine=='x0' else control
        sys.argv=[str(PROBES/script),*arguments];runpy.run_path(str(PROBES/script),run_name='__main__')
    except BaseException:traceback.print_exc();status=1
    imported={}
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path and Path(path).is_file() and str(ROOT/'notes/review-evidence') in str(path):imported[str(Path(path).relative_to(ROOT))]=sha(path)
    record['imported_review_inputs']=imported
record.update(exit_code=status,elapsed_seconds=time.monotonic()-start,after={str(p.relative_to(ROOT)):sha(p) for p in targets})
record['stable']=before==record['after'];record['outputs']={name:{'path':label+'.'+name,'sha256':sha(HERE/(label+'.'+name))} for name in ('stdout','stderr')}
with (HERE/(label+'.json')).open('x') as out:json.dump(record,out,indent=2);out.write('\n')
print(json.dumps({'label':label,'exit_code':status,'stable':record['stable'],'elapsed_seconds':record['elapsed_seconds']}));sys.exit(status)
