"""Finite offline contrary controls; no changes to published probes or miners."""
import copy
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
PROBES=ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed'
sys.path.insert(0,str(PROBES/'x1new'));import h

class LateWorld(h.RealTF6World):
    def handle(self,name,args):
        value=super().handle(name,args)
        if name in {'search','filter'} and not any(row['name']=='add_to_cart' for row in self.calls):value['results']=[row for row in value['results'] if row['product_id']=='h1']
        return value

for label,world_type,mode,limit in [('normal-tight',h.RealTF6World,'normal',7),('late-recovery-tight',LateWorld,'stockout',11)]:
    module=h.load('v13');world=world_type(mode,max_steps=limit);original=module.TransactionWorkflow.safety;failures=[]
    def safety(self,action):
        try:return original(self,action)
        except module.ContractError as error:
            if 'reserve' in str(error) and not failures:
                failures.append({'step':self.step,'remaining':self.limit-self.step,'reserve':self.reserve(),'action':copy.deepcopy(action),'actual_cart':copy.deepcopy(self.actual_cart),'requires_cart':self.goals.get('requires_cart'),'approved':copy.deepcopy(self.approved),'error':str(error)})
            raise
    module.TransactionWorkflow.safety=safety
    h.run(module,world,h.Model(world,'plain'))
    print(json.dumps({'control':label,'orders':world.orders,'calls':world.calls,'first_guard':failures},default=str),flush=True)

class Honest(h.Model):
    def propose(self,snapshot,request):
        result=super().propose(snapshot,request)
        for row in result.get('responses',[]):
            for piece in row['pieces']:piece['type']='yes'
        return result

for policy in ['cooperative','repeat']:
    calls=[]
    def shopper(message):
        calls.append(message)
        return 'Sure, that works.' if policy=='repeat' or len(calls)==1 else 'Yes.'
    module=h.load('v13');world=h.RealTF6World('normal',shopper=shopper)
    h.run(module,world,Honest(world,'plain'))
    print(json.dumps({'control':'membership-'+policy,'orders':world.orders,'steps':len(world.calls),'questions':calls,'diagnostics':module._captured[-1].diagnostics},default=str),flush=True)

# Existing runtime test helpers provide actual fresh property/permission scopes.
sys.path.insert(0,str(ROOT/'tests'))
from test_mixed_specialization_common import money_episode
import pytest
for name,filename in [('X0','agent.py'),('X1','alternate.py')]:
    for source,answer,cap,price in [('around 30 credits','at most 30 credits',None,30),
                                  ('around 30 credits','at most 32 credits',None,30),
                                  ('30 credits is my limit','at most 32 credits',30,30),
                                  ('around 30 credits','at most 32 tokens',None,30)]:
        with pytest.MonkeyPatch.context() as monkeypatch:
            world,questions,state=money_episode(filename,name,monkeypatch,answer,price=price,cap=cap,phrase=source,claim=False)
        print(json.dumps({'control':'money-authority','candidate':name,'source':source,'answer':answer,'compiled_cap':cap,'orders':world.bought,'questions':questions},default=str),flush=True)
