"""Read-only actual-entrypoint audit of original monetary direction ownership."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests'))
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P

os.environ['ORO_PARITY_ARTIFACTS']='0'


def episode(filename,name,phrase,answer,price,*,cap=None):
    questions=[];states=[]
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode()
            value['environment']['policy_view']['query']='Buy one red item, spend '+phrase+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['budget']=cap;value['questions_limit']=2
            value['money_uncertainties']=[{'source_id':'query','quote':phrase,'value':'30','unit':'credits'}]
            return value
        def respond(self,envelope):
            action=envelope['action']
            if action['name']=='AskShopper':
                semantic=not action['args']['message'].startswith('May I buy')
                self.reply=answer if semantic else 'Yes.'
                questions.append({'text':action['args']['message'],'answer':self.reply,'meaning':semantic})
            result=super().respond(envelope)
            if action['name']=='AskShopper' and not action['args']['message'].startswith('May I buy'):self.approved=None
            return result
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):
            proposal['financial_unknown']=[{'source':'query','quote':phrase,'amount':'30','currency':'credits'}]
    world=World();module=P.C.load(target(filename));original=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
    module.ProxyClient=lambda **kwargs:(P.ScriptedProxy if name=='X0' else Proxy)(world)
    module.agent_main(world.episode())
    state=states[-1];parser=module._source_money_comparisons if name=='X0' else module.monetary_restrictions
    return {'candidate':name,'phrase':phrase,'relation_answer':answer,'price':price,'scalar_budget':cap,
        'bought':world.bought,'questions':questions,'calls':world.calls,
        'initial_parser_rows':list(parser(phrase,'credits')),
        'registered_debts':copy.deepcopy(state.money_uncertainties if name=='X0' else state.financial_unknown),
        'retained_answers':copy.deepcopy(state.money_answers if name=='X0' else state.financial_answers),
        'diagnostics':copy.deepcopy(state.advisory_diagnostics if name=='X0' else state.diagnostics),
        'source_sha256':hashlib.sha256(target(filename).read_bytes()).hexdigest()}


def main():
    cases=[(phrase,'at most 30 credits',price) for phrase in (
        'no less than 30 credits','not lower than 30 credits','equal to 30 credits',
        'exactly 30 credits','at least 30 credits','around 30 credits',
        'at most 30 credits','under 30 credits') for price in (29,30,31)]
    cases +=[(phrase,answer,price) for phrase,answer,price in (
        ('equal to 30 credits','exactly 30 credits',29),
        ('equal to 30 credits','exactly 30 credits',30),
        ('equal to 30 credits','around 30 credits',29),
        ('equal to 30 credits','Yes.',29),
        ('around 30 credits','at least 30 credits',29),
        ('around 30 credits','at least 30 credits',31))]
    rows=[]
    for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
        for phrase,answer,price in cases:
            row=episode(filename,name,phrase,answer,price);rows.append(row)
            print(json.dumps({'candidate':name,'phrase':phrase,'answer':answer,'price':price,'bought':row['bought'],'questions':len(row['questions']),'debts':len(row['registered_debts']),'parser':row['initial_parser_rows']}),flush=True)
    destination=Path(__file__).with_name('results.json')
    if destination.exists():raise SystemExit('Refusing to overwrite audit results')
    destination.write_text(json.dumps({'evidence':'read-only scripted actual-entrypoint monetary direction audit','results':rows},indent=2,default=str)+'\n')


if __name__=='__main__':main()
