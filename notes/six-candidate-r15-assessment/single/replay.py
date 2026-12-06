"""Focused read-only review replay; all outputs belong to the new assessment.

Historical source loading uses immutable Git objects with canonical filenames.
No reviewer restoration or aggregate writer is called. Each process imports one
reviewer's harness only, avoiding shared module/fixture contamination.
"""
import hashlib,importlib.util,json,os,pathlib,runpy,subprocess,sys,tempfile,time,types
sys.dont_write_bytecode=True
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent
kind,name=sys.argv[1:3];label=kind+'-'+name
before=json.loads((OUT/'before.json').read_text());started=time.monotonic();controls={}
def load(path,n):
 s=importlib.util.spec_from_file_location(n,path);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
with tempfile.TemporaryDirectory(prefix='oro-r15-single-git-') as tmp:
 if kind=='kevin':
  folder=ROOT/'notes/review-evidence/kevin-probes/r15-62b7640/review-single'
  assert name in {'r15_multiunit_regr','r15_quote_fee','r15_buytool','r15_approval'}
  sys.path[:0]=[str(ROOT/'tests'),str(ROOT.parents[1]/'public/oro'),str(ROOT/'notes/review-evidence/kevin-probes/r11-7a65782/S0')]
  import harness,pytest
  fake=types.ModuleType('lib15');fake.A={};fake.SLOTS=('S0old','S0','S1old','S1')
  class MP:
   def __enter__(self):
    self.mp=pytest.MonkeyPatch()
    for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):self.mp.delenv(key,raising=False)
    return self.mp
   def __exit__(self,*args):self.mp.undo()
  fake.MP=MP
  for slot,filename in [('S0','agent.py'),('S1','alternate.py')]:
   fake.A[slot]=load(ROOT/'implementations/single_precision'/filename,'r15_assessment_'+slot)
   raw=subprocess.check_output(['git','show','5963aa9:implementations/single_precision/'+filename],cwd=ROOT)
   p=pathlib.Path(tmp)/slot/filename;p.parent.mkdir();p.write_bytes(raw)
   controls[filename]={'git_object':'5963aa9:implementations/single_precision/'+filename,'sha256':hashlib.sha256(raw).hexdigest(),'canonical_filename':p.name}
   fake.A[slot+'old']=load(p,'r15_assessment_old_'+slot)
  sys.modules['lib15']=fake;script=folder/'probes'/(name+'.py')
 else:
  assert kind=='wesley' and name in {'r19_s6_money_recovery','r19_s8_appraisal'}
  folder=ROOT/'notes/review-evidence/wesley-probes/round19-62b7640/single';script=folder/(name+'.py')
  sys.path.insert(0,str(folder));os.environ['ORO_PRIVATE_ROOT']=str(ROOT)
 try:runpy.run_path(str(script),run_name='__main__')
 finally:
  changed=[p for p,v in before['files'].items()if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=v['sha256']]
  record={'head':before['head'],'command':f'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python notes/six-candidate-r15-assessment/single/replay.py {kind} {name}','script':str(script.relative_to(ROOT)),'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),'seconds':time.monotonic()-started,'git_controls':controls,'originals_changed':changed,'stable':not changed,'scope':'Focused individual diagnostic, not full reviewer corpus or real-model accuracy.'}
  with (OUT/(label+'.command.json')).open('x')as f:json.dump(record,f,indent=2);f.write('\n')
  assert not changed,changed
