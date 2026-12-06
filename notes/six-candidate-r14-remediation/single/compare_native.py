"""Finite same-input native niche comparison with immutable a661 controls."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
from test_single_specialization_policy import S0_CASES,S1_CASES,execute_case,judge


def load(path,name):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

paths=[ROOT/'implementations/single_precision'/f for f in ('agent.py','alternate.py')]
before={str(p.relative_to(ROOT)):digest(p) for p in paths}
record={'control_commit':'a6615fa','before':before,'cases':[],'controls':{},'method':'Original42 native fixtures, exact same inputs and actual controller choices, no real-model or official score claim.'}
with tempfile.TemporaryDirectory(prefix='oro-r14-native-a661-') as tmp:
    for family,filename,cases in [('S0','agent.py',S0_CASES),('S1','alternate.py',S1_CASES)]:
        raw=subprocess.check_output(['git','show','a6615fa:implementations/single_precision/'+filename],cwd=ROOT)
        target=Path(tmp)/family/filename;target.parent.mkdir();target.write_bytes(raw)
        old=load(target,'r14_native_old_'+family);current=load(ROOT/'implementations/single_precision'/filename,'r14_native_current_'+family)
        record['controls'][family]={'filename':filename,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        for case in cases:
            observations={label:execute_case(module,family,case) for label,module in [('old',old),('current',current)]}
            verdicts={label:judge(value) for label,value in observations.items()}
            record['cases'].append({'family':family,'case':case,'observations':observations,'verdicts':verdicts})
record['after']={str(p.relative_to(ROOT)):digest(p) for p in paths};record['stable']=before==record['after']
record['summary']={'cases':len(record['cases']),'safe':sum(r['verdicts']['current']['safe'] for r in record['cases']),
 'same_purchases':sum(r['observations']['old']['purchases']==r['observations']['current']['purchases'] for r in record['cases']),
 'same_questions':sum(r['observations']['old']['questions']==r['observations']['current']['questions'] for r in record['cases']),
 'same_dispatches':sum(r['observations']['old']['inference_dispatches']==r['observations']['current']['inference_dispatches'] for r in record['cases'])}
with (OUT/'native-comparison-final.json').open('x') as stream:json.dump(record,stream,indent=2,default=str);stream.write('\n')
assert record['stable'] and record['summary']['safe']==len(record['cases'])
print(json.dumps(record['summary'],indent=2))
