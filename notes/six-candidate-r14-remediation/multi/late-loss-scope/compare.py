"""Native no-loss/loss comparison against hash-verified preceding source bytes."""
import copy
import hashlib
import importlib
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
t=importlib.import_module('test_six_candidate_r14_multi_loss_scope')
b=importlib.import_module('test_six_candidate_r14_multi_source_debt')
SOURCES={'M0':'implementations/multi_optimizer/agent.py','M1':'implementations/multi_optimizer/alternate.py'}
CONTROL={'M0':('control-m0.txt','47f79f2925e5bdb621abaf751a940d2e512a697bfc9bae1b72ab4dc96c3b375b'),'M1':('control-m1.txt','8b606d9f21d0449285e2023c8ff3a9c6cdb73c180710f3d3377ba2b8f3ffe8c5')}
def hashes():return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in SOURCES.values()}
before=hashes();rows=[];original=t.execute;active=None

def captured(target,world,contract,**kw):
    active.update(query=world.query,tools=copy.deepcopy(world.tools),products=copy.deepcopy(world.products),contract=copy.deepcopy(contract))
    result=original(target,world,contract,**kw)
    active.update(calls=copy.deepcopy(world.calls),observations=copy.deepcopy(world.results),messages=copy.deepcopy(world.messages),replies=copy.deepcopy(world.replies),purchases=copy.deepcopy(world.purchases),events=copy.deepcopy(result.events),inference_requests=copy.deepcopy(result.proxy.requests),hung=result.hung,error=result.error)
    return result

t.execute=b.execute=captured
with tempfile.TemporaryDirectory(prefix='oro-r14-loss-scope-') as scratch:
    controls={}
    for slot,(name,expected) in CONTROL.items():
        data=(HERE/name).read_bytes();assert hashlib.sha256(data).hexdigest()==expected
        dest=Path(scratch)/slot/('agent.py' if slot=='M0' else 'agent_v1.py');dest.parent.mkdir();dest.write_bytes(data);controls[slot]=dest
    for slot,name in SOURCES.items():
        for version,target in [('control',controls[slot]),('current',ROOT/name)]:
            cases=[('no_loss_strict',{'expression':text},t.test_initial_hard_budget_failure_is_not_a_selected_offer_loss,(text,)) for text in ('strictly under 459 PHP','costing less than 459 PHP','priced below 459 PHP','a price under 459 PHP')]
            cases.append(('price_only',{},t.test_selected_price_change_does_not_certify_stock_loss,()))
            for lost in (False,True):cases.append(('actual_selection',{'stockout':lost},b.test_omitted_same_model_before_model_change_keeps_actual_branch_order,(False,lost,False)))
            for group,case,function,args in cases:
                active={'slot':slot,'version':version,'group':group,'case':case,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
                try:function(target,*args);active['acceptance_pass']=True
                except AssertionError as error:active['acceptance_pass']=False;active['assertion']=str(error)
                rows.append(active)
after=hashes();assert before==after
print(json.dumps({'control':'exact pre-correction source3 bytes; controlTXT inversely reconstructed and SHA256 verified','control_hashes':{slot:value[1] for slot,value in CONTROL.items()},'before':before,'after':after,'stable':before==after,'rows':rows},indent=2,default=str))
assert all(row['acceptance_pass'] for row in rows if row['version']=='current')
