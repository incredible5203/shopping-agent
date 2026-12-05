"""Current-source offline meaning/approval and monetary boundary controls.

Adapted from the unchanged round-seven assessment helper. New-path output only. A Yes to a meaning question deliberately
does not set the fixture planner's purchase-approval flag. A subsequent purchase
question must receive its own reply. Explicit withdrawal is a separate control.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

ROOT=Path('/work/_tensor/oro/private/oro')
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P

ROWS=[]


def episode(name, first, *, meaning_yes=False, approve_yes=False, withdraw_yes=False,
            messages=None, step_limit=28, price=30, phrase=None):
    log={};questions=[]
    def classify(text, document):
        if text==first and withdraw_yes:
            return [('Fine','accept'),('but I want it in black','condition')]
        return [(text,'accept' if text=='Yes.' or text==first else 'no_preference')]
    class World(P.CartWorld):
        def __init__(self):
            super().__init__();self.rows['a']['price']=price
        def episode(self):
            ep=super().episode();view=ep['environment']['policy_view'];view['max_steps']=step_limit
            if phrase:
                view['query']=f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            if messages is not None:view['query']+=f' Use at most {messages} shopper messages.'
            return ep
        def compile(self,snapshot):
            proposal=super().compile(snapshot)
            if phrase:proposal['budget']=30
            if messages is not None:proposal['questions_limit']=messages
            if name=='X0':P.attach(proposal,snapshot,name,classify,log)
            return proposal
        def respond(self,envelope):
            action=envelope['action'];message=action['args'].get('message','')
            kind=None
            if action['name']=='AskShopper':
                if not questions:self.reply=first;kind='first_purchase_question'
                elif 'mean only permission' in message:
                    self.reply='Yes.' if meaning_yes else 'No preference.';kind='meaning_only'
                elif 'withdraw' in message.casefold():
                    self.reply='Yes.' if withdraw_yes else 'No, keep that condition.';kind='withdrawal'
                else:
                    self.reply='Yes.' if approve_yes else 'No preference.';kind='separate_purchase_approval'
                questions.append({'kind':kind,'message':message,'reply':self.reply})
            result=super().respond(envelope)
            if kind in {'meaning_only','withdrawal'}:self.approved=None
            return result
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):
            P.attach(proposal,snapshot,name,classify,log)
            if withdraw_yes:
                pending=next((source for source,row in snapshot.get('pending',{}).items() if row.get('material')),None)
                if pending:
                    proposal['next']['question']={'kind':'condition_withdrawal','source':pending}
    world=World();module=P.C.load(P.TARGETS['source'][name]);P.C.env()
    P.C.install(module,(P.ScriptedProxy if name=='X0' else Proxy)(world))
    error=None
    try:module.agent_main(world.episode())
    except Exception as exc:error=repr(exc)
    return {'candidate':name,'first':first,'meaning_yes':meaning_yes,'approve_yes':approve_yes,
            'withdraw_yes':withdraw_yes,'messages_limit':messages,'step_limit':step_limit,
            'price':price,'phrase':phrase,'bought':world.bought,'finished':world.finished,
            'steps':len(world.calls),'questions':questions,'calls':world.calls,
            'responses':world.responses,'interpretations':log,'error':error,
            'requests':[{'model':r.get('model'),'reasoning':r.get('reasoning')} for r in world.requests]}


for name in ('X0','X1'):
    for meaning_yes,approve_yes in ((False,False),(True,False),(True,True)):
        ROWS.append(episode(name,'Go on then, grab it.',meaning_yes=meaning_yes,approve_yes=approve_yes))
    for messages in (1,2,3):
        ROWS.append(episode(name,'Go on then, grab it.',meaning_yes=True,approve_yes=True,messages=messages))
    ROWS.append(episode(name,'Fine, but I want it in black.',withdraw_yes=True,approve_yes=True))
    for price in (29,30,31):
        for phrase in ('not over 30 credits','not going over 30 credits'):
            ROWS.append(episode(name,'Yes.',price=price,phrase=phrase))
    module=P.C.load(P.TARGETS['source'][name])
    parser=module._source_money_comparisons if name=='X0' else module.monetary_restrictions
    for phrase in ('not over 30 credits','not going over 30 credits'):
        print(json.dumps({'candidate':name,'money_parser':phrase,'parsed':list(parser(phrase,'credits'))}),flush=True)
    for row in [r for r in ROWS if r['candidate']==name]:
        print(json.dumps({key:row[key] for key in ('candidate','first','meaning_yes','approve_yes','withdraw_yes','messages_limit','price','phrase','bought','steps','questions','error')},ensure_ascii=False),flush=True)

(OUT/'recovery-money-v2.json').write_text(json.dumps(ROWS,indent=2,ensure_ascii=False)+'\n')
