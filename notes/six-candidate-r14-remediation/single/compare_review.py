"""Read-only inspected R14 diagnostic replay against exact a661 sources.

Canonical source filenames preserve adapter dispatch. Historical restore loaders,
winners and aggregate replay scripts are never executed. Script stdout belongs
only to a caller-selected new record in this remediation directory.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-single/probes'
name = sys.argv[1]
label = sys.argv[2] if len(sys.argv)>2 else name+'-comparison'
assert label and all(c.isalnum() or c in '-_' for c in label)
assert name in {'r14_wording','r14_money','r14_trigger','r14_approval','r14_multiunit','r14_tf6_sweep','r14_checkout_published'}
sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes'))
sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-single/probes'))
import lib
# No caller may use historical probe-directory writers.
def forbidden(*args, **kwargs):
    raise AssertionError('historical writer is outside this replay contract')
lib.load_old = forbidden
import lib13
lib13.load_prev = forbidden


def load(path, module_name):
    spec=importlib.util.spec_from_file_location(module_name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[module_name]=module;spec.loader.exec_module(module)
    return module


def hashes():
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [ROOT/'implementations/single_precision'/f for f in ('agent.py','alternate.py')]+[ROOT/'miners/01_single_precision'/f for f in ('agent.py','agent_v1.py')]}

before=hashes();started=time.monotonic();controls={}
with tempfile.TemporaryDirectory(prefix='oro-r14-single-a661-') as tmp:
    modules={}
    for slot,filename in [('S0','agent.py'),('S1','alternate.py')]:
        modules[slot]=load(ROOT/'implementations/single_precision'/filename,'r14_repaired_'+slot)
        raw=subprocess.check_output(['git','show','a6615fa:implementations/single_precision/'+filename],cwd=ROOT)
        target=Path(tmp)/slot/filename;target.parent.mkdir();target.write_bytes(raw)
        controls[filename]={'git_object':'a6615fa:implementations/single_precision/'+filename,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'canonical_filename':target.name}
        modules[slot+'old']=load(target,'r14_start_'+slot)
    fake=types.ModuleType('r14lib');fake.A=modules;fake.MP=lib.MP;fake.SLOTS=('S0old','S0','S1old','S1');fake.OLD='<disabled-historical-loader>'
    lib13.A=modules;sys.modules['r14lib']=fake;sys.path.insert(0,str(PROBES))
    try:
        runpy.run_path(str(PROBES/(name+'.py')),run_name='__main__')
    finally:
        after=hashes()
        record={'command':f'PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python notes/six-candidate-r14-remediation/single/compare_review.py {name}',
                'script':str((PROBES/(name+'.py')).relative_to(ROOT)),'script_sha256':hashlib.sha256((PROBES/(name+'.py')).read_bytes()).hexdigest(),
                'elapsed_seconds':time.monotonic()-started,'controls':controls,'before':before,'after':after,'stable':before==after,
                'scope':'Scripted actual entrypoints. Published cases are development evidence, not held-out or official scores. No historical writer or winner executed.'}
        with (OUT/(label+'.command.json')).open('x') as stream:json.dump(record,stream,indent=2);stream.write('\n')
        assert before==after
