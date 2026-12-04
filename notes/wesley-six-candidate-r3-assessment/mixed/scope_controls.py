"""Additional truthful question-scope, negative-clause and deadline controls."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PROBES=ROOT/'notes/review-evidence/wesley-probes/round8-e139b4b/mixed'
sys.path[:0]=[str(HERE),str(PROBES),str(ROOT/'tests')]
import common7 as C
import x0world as A
import x1world as B
import tf6world as T
import independent_controls as I
from test_mining_runtime import TOOLS,plan,record


def optional_property_state(path,which,text):
    module=C.load(path);C.env();states=[]
    if which=='X0':
        original=module.LivePlan
        class Capture(original):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
        module.LivePlan=Capture
        world=A.SuiteWorld(shopper=A.Shopper(revise_budget=False,hidden=text,withdraw='No, I still want that.'))
        C.install(module,A.Proxy(world));telemetry=[];module.run_episode(world.episode(),telemetry=telemetry)
        state=states[0]
        return {'bought':world.bought,'questions':world.shopper.log,'clarifications':state.clarifications.summary(),
                'pending_conditions':state.pending_reply_conditions,'budget':state.plan.get('budget')}
    original=module.TransactionWorkflow
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    module.TransactionWorkflow=Capture
    world=B.SuiteWorld(generic=True,shopper=B.Shopper(hidden=text));C.install(module,B.Proxy(world));telemetry=[]
    module.run_episode(world.episode(),telemetry=telemetry);state=states[0]
    return {'bought':world.bought,'questions':world.shopper.log,'pending_conditions':state.pending,'budget':state.goals.get('budget')}


def no_preference_cannot_remove_initial_hard_rule(path,which):
    module=C.load(path)
    if which=='X0':
        state=module.LivePlan('Buy one red item, spend at most 100 credits. Ask for approval before buying.',copy.deepcopy(TOOLS),'mixed_adaptive')
        state.apply(plan(),0)
        state.observe(record(attributes={'color':'blue'}),'ReadItem',{'id':'a'},1,state.role('ReadItem',{'id':'a'}),state.catalog)
        state.apply({'requirements_complete':True,'clarification_candidates':[{'id':'color-answer','item':'1','field':'color','tool_name':'AskShopper','args':{'message':''},'message_path':['message']}]},1)
        task=next(row for row in state.work if row.get('kind')=='question')
        state.observe('No preference.','AskShopper',task['args'],2,state.role('AskShopper',task['args']),state.catalog)
        state.apply({'requirements_complete':True,'clarification_results':[{'id':'color-answer','source_id':'2','quote':'No preference.','status':'no_preference','requirement_ids':[]}],
                     'drops':[{'id':'requested-color','source_id':'2','quote':'No preference.'}]},2)
        return {'actual_question':task['args'],'retained_rule':state.requirements.get('requested-color'),'retired':state.retired_requirements,'clarifications':state.clarifications.summary()}
    world=B.SuiteWorld(generic=True);state=module.TransactionWorkflow(world.episode()['environment']['policy_view']);state.install({'goals':world.goals(),'interfaces':world.interfaces()})
    inspect={'tool':'view_product','args':{'product_id':'L02'}};interface=state.safety(inspect)
    state.observe(inspect,interface,world.rows['L02'],False)
    question={'tool':'message_shopper','args':{'message':''},'question':{'kind':'property','item':'1','field':'colour'}}
    interface=state.safety(question);source=state.observe(question,interface,'No preference.',False)
    try:
        state.install({'updates':[{'source':source,'quote':'No preference.','changes':[{'target':'test:colour','op':'withdraw'}]}]})
        error=None
    except module.ContractError as exc:error=str(exc)
    return {'actual_question':question,'source':source,'retained_rule':state.goals['tests'].get('colour'),'error':error}


def membership(path,which,reply):
    world=T.TF6Env(membership=reply)
    telemetry,error=T.run(world,which.lower(),path=path)
    return {'bought':world.bought,'questions':world.replies,'steps':len(world.calls),'error':error}


def negative_case(path,attribute,*,period):
    text='LED. I do not want halogen.' if period else 'LED only, I do not want halogen.'
    rows=B.catalogue();rows['L02']['attributes']['bulb type']=attribute;seen=[]
    def changes(world,source):
        return [{'source':source,'quote':quote,'changes':[{'target':target,'op':'add','value':value}]} for quote,target,value in [
            ('LED.' if period else 'LED only','test:bulb',{'item':'1','field':'bulb type','op':'eq','value':'LED','hard':True,'quote':'LED.' if period else 'LED only'}),
            ('I do not want halogen.','test:nohalogen',{'item':'1','field':'bulb type','op':'ne','value':'halogen','hard':True,'quote':'I do not want halogen.'})]]
    def hook(world,snapshot,proposal):seen.append(copy.deepcopy(snapshot));return proposal
    world=B.SuiteWorld(generic=True,shopper=B.Shopper(hidden=text),rows=rows,hidden_updates=changes,hooks=[hook])
    _,_,telemetry,error,clock=B.run(world,path=path)
    return {**B.summary(world,telemetry,error,clock),'final_pending':seen[-1].get('pending'),'committed_tests':(seen[-1].get('goals') or {}).get('tests')}


def latency(path,seconds,enforce,*,revision=False):
    module=C.load(path);C.env();clock=C.Clock();dispatch=[]
    world=B.SuiteWorld(batch_membership=True,shopper=B.Shopper(revision='Actually my budget is now 2000 US cents.' if revision else None))
    class Proxy(B.Proxy):
        def post_verbose(self,route,json_data=None):
            if route!='/environment/call':
                dispatch.append({'start':clock.now,'configured_timeout':self.timeout,'latency':seconds})
                if enforce and seconds>self.timeout:
                    clock.now+=self.timeout;raise OSError('offline timeout honors configured client.timeout')
            return super().post_verbose(route,json_data)
    C.install(module,Proxy(world,seconds,clock),clock);telemetry=[];module.run_episode(world.episode(),telemetry=telemetry)
    return {**B.summary(world,telemetry,clock=clock),'dispatch':dispatch}


def main():
    result={}
    for target,paths in [('source',{'X0':ROOT/'implementations/mixed_adaptive/agent.py','X1':ROOT/'implementations/mixed_adaptive/alternate.py'}),
                         ('artifact',{'X0':ROOT/'miners/03_mixed_adaptive/agent.py','X1':ROOT/'miners/03_mixed_adaptive/agent_v1.py'})]:
        result[target]={}
        for which,path in paths.items():
            row={'binding':I.binding(path),'mandatory_rule_no_preference':no_preference_cannot_remove_initial_hard_rule(path,which),
                 'optional_property':{text:optional_property_state(path,which,text) for text in ['No preference.','Any bulb is fine.','Any bulb is fine, as long as it stays within my budget.','No preference. Keep it within my budget.']},
                 'membership':{reply:membership(path,which,reply) for reply in ['Yes.','No preference.']},
                 'new_natural':{text:I.cart(path,which,text) for text in ['I approve this purchase.','Please proceed with this exact purchase.','I would prefer to pass on that item.']}}
            if which=='X1':
                row['negative_case']={name:negative_case(path,attribute,period=period) for name,attribute,period in [('scalar_comma','LED',False),('scalar_period','LED',True),('hybrid_period','LED halogen',True),('multi_period',['LED','halogen'],True),('unknown_period',None,True)]}
                row['deadline']={f'{seconds}s_enforce={enforce}_revision={revision}':latency(path,seconds,enforce,revision=revision) for seconds,enforce,revision in [(25,True,False),(30,True,False),(30,True,True),(30,False,True)]}
            result[target][which]=row;print(target,which,'complete',flush=True)
    parity={which:all(result['source'][which][key]==result['artifact'][which][key] for key in result['source'][which] if key!='binding') for which in ['X0','X1']}
    with (HERE/'scope-controls.json').open('x') as out:json.dump({'source_artifact_parity':parity,'results':result},out,indent=2,default=str)
    print('parity',parity,flush=True)


if __name__=='__main__':main()
