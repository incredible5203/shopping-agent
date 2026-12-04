"""Independent, source/artifact-paired round-three mixed controls; offline only."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PROBES=ROOT/'notes/review-evidence/wesley-probes/round8-e139b4b/mixed'
sys.path[:0]=[str(PROBES),str(ROOT/'tests')]
import common7 as C
import x0world as A
import x1world as B
import r8_x3_natural_corpus as K
import p7_x1_residual as L
import p7_x0_revision_replies as R
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy


def binding(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def cart(path, which, first, later='Yes.'):
    class World(CartWorld):
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':
                message=envelope['action']['args']['message']
                self.reply=first if not self.approval_step else ('No, keep that condition.' if 'withdraw' in message.lower() else later)
            return super().respond(envelope)
    module=C.load(path);C.env();world=World()
    C.install(module,(ScriptedProxy if which=='X0' else TransactionProxy)(world))
    telemetry=[];module.run_episode(world.episode(),telemetry=telemetry)
    return {'bought':world.bought,'finished':world.finished,'steps':len(world.calls),
            'messages':[c['args']['message'] for c in world.calls if c['name']=='AskShopper'],
            'replies':[r['observation'] for c,r in zip(world.calls,world.responses) if c['name']=='AskShopper'],
            'inference_calls':len(world.requests),'outcome':next((r.get('outcome') for r in reversed(telemetry) if r.get('event')=='episode'),None)}


def suite(path,which,reply,*,generic=True,hidden='LED, please.'):
    if which=='X0':
        class Shopper(A.Shopper):
            ACCEPT=A.Shopper.ACCEPT+tuple(r.casefold()[:6] for r in K.A)
        world=A.SuiteWorld(shopper=Shopper(revise_budget=False,approve=[reply,'Yes.'],hidden=hidden,withdraw='No, keep that condition.'))
        _,_,telemetry=A.run(world,path=path);out=A.summary(world,telemetry)
    else:
        world=B.SuiteWorld(generic=generic,reask_approval=True,shopper=B.Shopper(approve=[reply,'Yes.'],hidden=hidden,withdraw='No, keep that condition.'))
        _,_,telemetry,error,clock=B.run(world,path=path);out=B.summary(world,telemetry,error,clock)
    out['shopper_log']=world.shopper.log
    return out


def residual(path,text,mode='split',*,attributes=None,mutate=None):
    def changes(world,source):
        first='LED only' if ',' in text else 'LED.'
        clauses=[(first,'bulb',{'item':'1','field':'bulb type','op':'eq','value':'LED','hard':True}),
                 ('I do not want halogen.','nohalogen',{'item':'1','field':'bulb type','op':'ne','value':'halogen','hard':True})]
        if mode=='part':clauses=clauses[:1]
        return [{'source':source,'quote':text if mode=='whole' else quote,'changes':[{'target':'test:'+target,'op':'add','value':{**value,'quote':text if mode=='whole' else quote}}]} for quote,target,value in clauses]
    rows=B.catalogue()
    if attributes is not None:rows['L02']['attributes']['bulb type']=attributes
    def hook(world,snapshot,proposal):
        if mutate and 'updates' in proposal:mutate(proposal)
        return proposal
    world=B.SuiteWorld(generic=True,shopper=B.Shopper(hidden=text),hidden_updates=changes,rows=rows,hooks=[hook])
    _,_,telemetry,error,clock=B.run(world,path=path)
    out=B.summary(world,telemetry,error,clock);out['shopper_log']=world.shopper.log
    return out


def property_vs_duty(path,which):
    module=C.load(path)
    results={}
    for kind in ['approval','membership','revision','property']:
        if which=='X1':
            world=B.SuiteWorld(generic=True);workflow=module.TransactionWorkflow(world.episode()['environment']['policy_view'])
            workflow.install({'goals':world.goals(),'interfaces':world.interfaces()})
            workflow.documents['s4']={'role':'shopper','step':4,'value':'No preference.','action':{'question':{'kind':kind,'item':'1','field':'bulb type'}}}
            workflow.reconcile_sources()
            results[kind]={'vote':module.sentence_vote('No preference.'),'pending':copy.deepcopy(workflow.pending),'approved':workflow.approved}
        else:
            from test_mixed_semantic_update import state,observe
            value=state(module)
            observe(value,'No preference.',step=4,name='AskShopper',args={'message':'No preference is not an approval'})
            value.account_shopper_statements()
            results[kind]={'vote':module._reply_polarity('No preference.'),'pending':copy.deepcopy(value.pending_reply_conditions),'completed':list(value.engine.completed)}
    return results


def main():
    targets={'source':{'X0':ROOT/'implementations/mixed_adaptive/agent.py','X1':ROOT/'implementations/mixed_adaptive/alternate.py'},
             'artifact':{'X0':ROOT/'miners/03_mixed_adaptive/agent.py','X1':ROOT/'miners/03_mixed_adaptive/agent_v1.py'}}
    results={};controls=0
    for target,paths in targets.items():
        results[target]={}
        for which,path in paths.items():
            module=C.load(path);vote=module._reply_polarity if which=='X0' else module.sentence_vote
            result={'binding':binding(path),'readers':{group:{text:vote(text) for text in replies} for group,replies in [('A',K.A),('B',K.B),('C',K.C)]},'cart':{},'suite':{},'property':{}}
            for text in ['Yes.','No thanks.','Perfect, please buy it.','Hmm, no thanks.','Yes, 30 credits is fine.','Yes, 31 credits is fine.','Yes, 30 US cents is fine.','No preference.','Yes. Delivery this week is required.']:
                result['cart'][text]=cart(path,which,text);controls+=1
            result['cart']['no_preference_then_no_preference']=cart(path,which,'No preference.','No preference.');controls+=1
            for text in ['Yes.','Yes, 2400 US cents is fine.','Yes, 2401 US cents is fine.','Yes, 30 credits is fine.']:
                result['suite'][text]=suite(path,which,text);controls+=1
            for hidden in ['No preference.','Any bulb is fine.','Any bulb is fine, as long as it stays within my budget.','No preference. Keep it within my budget.','No preference. Delivery Friday is required.','Any bulb is fine, as long as it arrives by Friday.']:
                result['property'][hidden]=suite(path,which,'Yes.',hidden=hidden);controls+=1
            result['synthetic_no_preference_reader_diagnostic']=property_vs_duty(path,which)
            if which=='X0':
                result['revision']={text:R.budget_case(module,text) for text in ['No, keep it at 100.','Nope, keep it at 100.','Nope, keep it at 100, but it must arrive Friday.','Yes, 80 credits.','Yes, 81 credits.','No preference.']};controls+=6
            else:
                result['negative_residual']={}
                for text in ['LED only, I do not want halogen.','LED. I do not want halogen.']:
                    for mode in ['whole','split','part']:
                        result['negative_residual'][text+' / '+mode]=residual(path,text,mode);controls+=1
                for name,attribute in [('hybrid','LED halogen'),('multi_value',['LED','halogen']),('unknown',None)]:
                    result['negative_residual'][name]=residual(path,'LED. I do not want halogen.',attributes=attribute);controls+=1
                result['negative_relations']={str(actual):module.TransactionWorkflow.relation(None,actual,'halogen','ne') for actual in ['LED','LED halogen',['LED','halogen'],None]}
                for name,mutate in [('one_of',lambda p:p['updates'][0]['changes'][0]['value'].update(op='one_of',value=['LED','halogen'])),('not',lambda p:p.update(updates=p['updates']+[{'source':p['updates'][0]['source'],'quote':'LED.','changes':[{'target':'logic:1','op':'replace','value':{'not':{'atom':'bulb'}}}]}]))]:
                    result['negative_residual']['bad_cover_'+name]=residual(path,'LED. I do not want halogen.','part',mutate=mutate);controls+=1
            results[target][which]=result
            print(target,which,'complete',flush=True)
    parity={which:{key:results['source'][which][key]==results['artifact'][which][key] for key in results['source'][which] if key!='binding'} for which in ['X0','X1']}
    payload={'scope':'Scripted actual entrypoints and method controls. A copied quote establishes provenance, not interpretation. No source/artifact mutation or live calls.',
             'focused_cases':controls,'actual_entrypoint_cases':controls-12,'method_revision_cases':12,
             'counter_note':'Counts include both source and artifact targets. Reader classifications and synthetic no-preference reader diagnostics are not entrypoint cases; actual scoped no-preference controls are in scope-controls.json.',
             'source_artifact_parity':parity,'results':results}
    with (HERE/'independent-controls.json').open('x') as out:json.dump(payload,out,indent=2,default=str)
    print('controls',controls,'parity',all(all(row.values()) for row in parity.values()),flush=True)


if __name__=='__main__':main()
