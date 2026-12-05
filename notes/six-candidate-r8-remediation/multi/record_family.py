"""Seal passing source gates and untouched historical MULTI inputs."""
from pathlib import Path
import hashlib
import json
import subprocess
import family_gate as F

summaries={}
for label,expected in [('family-sixth',3899),('source-sixth-parity',210),('source-sixth-tf6',6)]:
    report=json.loads((F.OUT/(label+'-result.json')).read_text())
    assert report['exit_code']==0 and report['inputs_stable']
    assert report['counts']=={'tests':expected,'failures':0,'errors':0,'skipped':0}
    assert all(report['policy_ast_unchanged'].values())
    for row in report['after']:
        assert F.bound(F.ROOT/row['path'])==row,row['path']
    for key in ('stdout','stderr','junit'):
        row=report[key];assert F.bound(F.ROOT/row['path'])==row
    summaries[label]={'counts':report['counts'],'result':F.bound(F.OUT/(label+'-result.json')),'invocation':F.bound(F.OUT/(label+'-invocation.json'))}
trace=json.loads((F.OUT/'final-traces-v5.json').read_text())
assert trace['count']==24 and trace['inputs_stable']
for row in trace['after']:assert F.bound(F.ROOT/row['path'])==row
for row in trace['results']:assert row['error'] is None

historical=[]
tree=subprocess.check_output(['git','ls-tree','-r',F.START],cwd=F.ROOT,text=True)
for entry in tree.splitlines():
    metadata,path=entry.split('\t',1)
    protected=path.startswith('tests/test_multi') and path.endswith('.py') or path.startswith('notes/') and ('/multi/' in path or path.endswith('/multi.md'))
    if not protected:continue
    raw=(F.ROOT/path).read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert blob==metadata.split()[2],path
    historical.append({**F.bound(F.ROOT/path),'git_blob':blob})

inputs=[F.ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py','README.md','ALTERNATE.md')]+[F.ROOT/'tests/test_multi_r8_remediation.py',F.OUT.parent/'multi.md']
for path in inputs:
    if path.suffix=='.py':compile(path.read_bytes(),str(path),'exec')
    if path.name in ('agent.py','alternate.py'):assert len(path.read_bytes())<900000
F.write(F.OUT/'source-freeze.json',{'starting_commit':F.START,'status':'passed_source_gates','inputs':[F.bound(p) for p in inputs],'gates':summaries,'traces':F.bound(F.OUT/'final-traces-v5.json'),'new_r8_tests':1170,'historical_paths_unchanged':historical,'model_policy':'AST equal to starting revision; no inference-role/think/dispatch-cap change','limits':'offline development evidence, not live race or server acceptance'})
paths=sorted(p for p in F.OUT.rglob('*') if p.is_file())+[F.OUT.parent/'multi.md']
F.write(F.OUT/'evidence-index.json',{'files':[F.bound(p) for p in paths],'excludes_self':True,'self_binding':'final repository commit','source_freeze':F.bound(F.OUT/'source-freeze.json')})
print(json.dumps({'source_tests':3899,'new_r8_tests':1170,'parity':210,'recorded_tf6':6,'trace_episodes':24,'historical_paths_unchanged':len(historical),'sources':[F.bound(p) for p in inputs[:2]]}))
