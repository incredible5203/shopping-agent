"""Offline native source-debt comparison against immutable pre-reopen controls."""
import copy
import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tests'))
t=importlib.import_module('test_six_candidate_r14_multi_source_debt')
CONTROL='95a2ea185b2efbab45c5328b833f237cdc3c14ec'
SOURCES={'M0':'implementations/multi_optimizer/agent.py','M1':'implementations/multi_optimizer/alternate.py'}
EXPECTED={'M0':'2f1d9c7d82f73b2cbd10c6d9c98d5f37c75382f2f15abf422daf470a805f1714','M1':'0a469a1684eca92dee42c598ae0dcea0fe3a814929caff26310dcafc15a5aab2'}
def hashes():return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES.values()}
before=hashes();rows=[];original=t.execute;active=None

def captured(target,world,contract,**kw):
    row=active
    row.update(query=world.query,tools=copy.deepcopy(world.tools),products=copy.deepcopy(world.products),contract=copy.deepcopy(contract))
    result=original(target,world,contract,**kw)
    row.update(calls=copy.deepcopy(world.calls),observations=copy.deepcopy(world.results),messages=copy.deepcopy(world.messages),replies=copy.deepcopy(world.replies),purchases=copy.deepcopy(world.purchases),events=copy.deepcopy(result.events),inference_requests=copy.deepcopy(result.proxy.requests),hung=result.hung,error=result.error)
    return result

t.execute=captured
with tempfile.TemporaryDirectory(prefix='oro-r14-source-debt-') as scratch:
    controls={}
    for slot,name in SOURCES.items():
        data=subprocess.run(['git','show',CONTROL+':'+name],cwd=ROOT,check=True,stdout=subprocess.PIPE).stdout
        assert hashlib.sha256(data).hexdigest()==EXPECTED[slot]
        dest=Path(scratch)/slot/('agent.py' if slot=='M0' else 'agent_v1.py');dest.parent.mkdir();dest.write_bytes(data);controls[slot]=dest
    for slot,name in SOURCES.items():
        for version,target in [('control',controls[slot]),('current',ROOT/name)]:
            cases=[]
            for mode in ('omitted','unit','payable','wrong_field','wrong_direction','wrong_quote','wrong_rank'):
                for exhaustive in (False,True):cases.append(('cheapest',{'mode':mode,'exhaustive':exhaustive},t.test_cheapest_source_is_not_first_fit_when_extraction_omits_it,(mode,exhaustive)))
            for compiled in (False,True):
                for stockout in (False,True):
                    for exhaustive in (False,True):cases.append(('ordered',{'compiled_fallback':compiled,'stockout':stockout,'exhaustive':exhaustive},t.test_omitted_same_model_before_model_change_keeps_actual_branch_order,(compiled,stockout,exhaustive)))
            for tail in ('; otherwise do not buy anything','. Otherwise, do not buy anything','; notify me before doing anything','; also include a cable'):
                cases.append(('tail',{'tail':tail},t.test_missing_order_branch_cannot_hide_its_else_or_independent_duty,(tail,)))
            for group,case,function,args in cases:
                active={'slot':slot,'version':version,'group':group,'case':case,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
                try:function(target,*args);active['acceptance_pass']=True
                except AssertionError as error:active['acceptance_pass']=False;active['assertion']=str(error)
                rows.append(active)
after=hashes();assert before==after
print(json.dumps({'control':CONTROL,'control_hashes':EXPECTED,'before':before,'after':after,'stable':before==after,'rows':rows},indent=2,default=str))
assert all(row['acceptance_pass'] for row in rows if row['version']=='current')
