"""Fresh native source-control comparison for the unresolved semantic policy.

No live inference. Exact old sources are exported from Git to an ephemeral
directory. The existing episode helper deliberately refuses withdrawal.
"""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests'))
import pytest
import test_mixed_r8_remediation as R8
from test_mixed_specialization_common import R15

BASE='bad55bbd62fc98a6bafa5fb9f83c62b678606612'
paths={name:ROOT/'implementations/mixed_adaptive'/name for name in ['agent.py','alternate.py']}
before={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in paths.items()}
cases=[]
corpora=list(R8.H.APPROVE)+list(R15.APPROVE)
texts=['Right then, order that one.','Ah, nice — yes, buy it.',
       'Fantastic — get that one for me.',"Agreed, let's get it.",
       'Excellent choice, go for it.','Cool, sounds like the one.']
with tempfile.TemporaryDirectory(prefix='oro-r11-mixed-conflict-') as folder:
    old={}
    for name in paths:
        old[name]=Path(folder)/name
        old[name].write_bytes(subprocess.check_output(['git','show',BASE+':implementations/mixed_adaptive/'+name],cwd=ROOT))
    for label,selected in [('current',paths),('reviewed',old)]:
        for name,slot in [('agent.py','X0'),('alternate.py','X1')]:
            for text in texts:
                parts=next(parts for value,parts in corpora if value==text)
                parts=[(quote,'accept' if role=='answer' else role) for quote,role in parts]
                with pytest.MonkeyPatch.context() as monkeypatch:
                    monkeypatch.setattr(R8,'target',lambda filename,selected=selected:selected[filename])
                    result=R8.episode(name,slot,text,monkeypatch,parts=copy.deepcopy(parts))
                state=result['state']
                debt=state.reply_independent_obligations if slot=='X0' else state.selection_arguments
                cases.append({'checkpoint':label,'filename':name,'sha256':hashlib.sha256(selected[name].read_bytes()).hexdigest(),
                    'text':text,'parts':parts,'bought':result['bought'],'questions':result['questions'],
                    'calls':result['calls'],'retained_arguments':copy.deepcopy(debt)})
after={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in paths.items()}
print(json.dumps({'base':BASE,'before':before,'after':after,'stable':before==after,'cases':cases},indent=2,ensure_ascii=False))
