"""Independent, deterministic offline assessment of Wesley's mixed v1 claims.

Only our exact review snapshot and private scripted fixtures execute. No winner
archive, live service, inference API or original uncommitted review5 probe runs.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT), str(ROOT.parents[1] / 'public/oro')]
from test_mining_runtime import TOOLS, approval, plan, record, requirement, tool
from test_mixed_round4_remediation import CartWorld, ScriptedProxy

SOURCE = ROOT / 'miners/03_mixed_adaptive/agent_v1.py'
EXPECTED = '1c6ca9c726a69693eb8665c37b52e8194709dcdbdf49566669e42144b2fa4e3b'
spec = importlib.util.spec_from_file_location('wesley_mixed_review_snapshot', SOURCE)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)
m.time.sleep = lambda seconds: None
m.time.monotonic = lambda: 0.0
for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
    os.environ.pop(key, None)
ROWS = []

def keep(name, value, expected=None):
    if expected is not None:
        assert value == expected, (name, value, expected)
    ROWS.append({'case': name, 'result': value})
    return value


def state(query='Buy one red item, spend at most 100 credits. Ask for approval before buying.', **changes):
    value = m.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')
    value.apply(plan(record_bindings={'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'seller_path': ['seller']}, **changes), 0)
    return value


def observe(value, data, step=1, name='ReadItem', args=None):
    args = {'id': 'a'} if args is None else args
    value.observe(data, name, args, step, value.role(name, args), value.catalog)


def run(world):
    proxy = ScriptedProxy(world)
    m.ProxyClient = lambda **kwargs: proxy
    events = []
    dialogue = m.run_episode(world.episode(), telemetry=events)
    return {'steps': len(world.calls), 'purchases': list(world.bought), 'finished': world.finished,
            'planner_calls': len([r for r in world.requests if not r.get('tools')]),
            'actor_calls': len([r for r in world.requests if r.get('tools')]),
            'outcome': next((r.get('outcome') for r in reversed(events) if r.get('event') == 'episode'), None),
            'requests': world.requests, 'dialogue': dialogue}


def public(value):
    return {key: part for key, part in value.items() if key not in {'requests', 'dialogue'}}


def clause_probes():
    value = state()
    query = value.sources['query']['value']
    for name, row in [
        ('off_by_one', {'span': [1,len(query)], 'quote': query, 'kind':'hard', 'targets':['requested-color']}),
        ('final_punctuation_omitted', {'span':[0,len(query)-1], 'quote':query[:-1], 'kind':'hard', 'targets':['requested-color']}),
        ('missing_canonical_step_target', {'span':[0,len(query)], 'quote':query, 'kind':'quantity', 'targets':['max_steps']}),
    ]:
        trial = copy.deepcopy(value)
        try:
            trial.apply({'clauses':[row]},0)
            result = {'accepted':True,'clause_unresolved':trial.clause_unresolved}
        except m.PlanValidationError as error:
            result = {'accepted':False,'path':error.path,'reason':error.reason}
        keep('F1.'+name,result)
    row={'span':[0,len(query)],'quote':query,'kind':'hard','targets':['requested-color','budget','1']}
    value.apply({'clauses':[row],'coverage_complete':False},0)
    keep('F1.inventory_false_sets_clause_pending',value.clause_unresolved,True)
    value.apply({'coverage_complete':True},1)
    keep('F1.flag_alone_does_not_clear_clause_pending',value.clause_unresolved,True)
    value.apply({'clauses':[row],'coverage_complete':True},2)
    keep('F1.valid_ledger_and_inventory_true_clear_pending',value.clause_unresolved,False)
    world=CartWorld()
    original=world.compile
    def malformed(snapshot):
        patch=original(snapshot);query=world.episode()['environment']['policy_view']['query']
        patch['clauses']=[{'span':[1,len(query)],'quote':query,'kind':'hard','targets':['requested-color']}]
        return patch
    world.compile=malformed
    result=run(world)
    keep('F1.entrypoint_repeated_bad_ledger',public(result))
    assert result['steps']==0 and result['outcome']=='initial_plan_unresolved'
    repairs=[json.loads(r['messages'][-1]['content']).get('guard_feedback',[]) for r in result['requests'] if not r.get('tools')]
    keep('F1.repair_feedback',repairs)
    keep('Low.actual_planner_prompt_bytes',len(m._PLANNER.encode()))


def polarity_probes():
    texts=['Yes.','No.','No thanks.','Not a problem, go ahead','Yes, please proceed.',"Yes, that's correct.",'Yes, I approve the purchase.','Yes, it does.','Okay, buy it.','No, thanks.','No, keep red.','Nope.','No problem, but please hurry.','No worries, but could you confirm the price?','No need to ask again, just buy it.',"Yes, that's my requirement.",'Yes, but not red.','Only if below 50 credits.']
    for text in texts:
        keep('F2.polarity:'+text,m._reply_polarity(text))
    for text in ['Yes.','Yes, please proceed.','No problem, but please hurry.']:
        result=run(CartWorld(reply=text))
        keep('F2.entrypoint:'+text,public(result))
    value=state(query='Buy one red widget, spend at most 100 credits. Ask for approval before buying.',
        item_intents=[{'item':'1','kind':'widget','generic':False,'source_id':'query','quote':'widget'}],procedures=[approval(applies_to='buy')],questions_limit=1)
    observe(value,record(title='Red widget',currency='credits'))
    value.apply({'evidence_questions':[{'kind':'membership_approval','id':'a','item':'1','procedure_id':'approval','tool_name':'AskShopper','args':{'message':''},'message_path':['message']}]},1)
    task=value.work[-1]
    observe(value,'No problem, but please hurry.',2,'AskShopper',task['args'])
    keep('F2.combined_idiom_membership',value.decision_evidence().member(value,('a',''),'1'),'nonmember')
    # The exclusion is tied to current membership facts, not an immutable ban.
    observe(value,record(title='Red widget revised',currency='credits'),3)
    keep('F2.changed_identity_reopens_membership',value.decision_evidence().member(value,('a',''),'1'),'unresolved')


def pending_budget(reply, question_limit=3):
    value=state(procedures=[approval(applies_to='buy')],questions_limit=question_limit)
    observe(value,record(currency='credits'))
    text='Actually, I can only spend 80 credits now.'
    observe(value,text,2,'AskShopper',{'message':'Any changes?'})
    value.apply({'budget':80,'rule_updates':[{'field':'budget','source_id':'2','quote':text}]},2)
    task=next(row for row in value.work if row.get('kind')=='question')
    allowed=value.guard('AskShopper',task['args'],steps_left=20)
    if reply is not None:
        observe(value,reply,3,'AskShopper',task['args'])
        value.apply({},3)
    return value,task,allowed


def revision_probes():
    value,task,allowed=pending_budget(None,2)
    keep('F3.blocking_confirmation_competes_with_approval',{'questions_used':value.questions_used,'questions_limit':2,'guard':list(allowed),'pending':list(value.pending_rule_revisions)})
    for reply in ['Yes.','No.',"Yes, that's correct.",'Yes, please change it.','No, keep it at 100.','No, thanks.']:
        value,task,_=pending_budget(reply,4)
        keep('F3.budget_confirmation:'+reply,{'budget':value.plan['budget'],'pending':list(value.pending_rule_revisions),'repeat_guard':list(value.guard('AskShopper',task['args'],steps_left=20))})
    for initial in ['keep red, not blue','Do not switch to blue.']:
        for reply in [None,'Yes.','No.','Yes, keep red.']:
            value=state(procedures=[],questions_limit=6)
            observe(value,record(currency='credits',attributes={'color':'blue'}))
            observe(value,initial,2,'AskShopper',{'message':'Any color changes?'})
            value.apply({'requirements':[requirement(value='blue',source_id='2',quote=initial)]},2)
            task=next(row for row in value.work if row.get('kind')=='question')
            if reply is not None:
                observe(value,reply,3,'AskShopper',task['args'])
                value.apply({},3)
            keep('F3.negated_change:'+initial+':'+str(reply),{'color':value.requirements['requested-color']['value'],'pending':list(value.pending_revisions),'question':task['args']['message'],'buy_guard':list(value.guard('Finish',{'mode':'buy','id':'a','quantity':1},steps_left=20))})


def outcome_probes():
    cases={
        'flagged_stockout':{'error':{'code':'stockout'},'recoverable':True},
        'unflagged_out_of_stock':{'error':{'code':'out_of_stock'}},
        'explicit_error_sentence':{'error':'Item L02 is out of stock; no order was placed.'},
        'failed_ordered_false':{'status':'failed','ordered':False},
        'unknown_error':{'error':{'code':'after_commit_receipt_failure'}},
    }
    for name,data in cases.items():
        value=state()
        observe(value,record(currency='credits'))
        observe(value,data,2,'Finish',{'mode':'buy','id':'a','quantity':1})
        keep('F4.'+name,{'effect':value.action_outcomes['2']['effect'],'ambiguous':bool(value.ambiguous_effects),'retry_guard':list(value.guard('Finish',{'mode':'buy','id':'a','quantity':1},steps_left=20))})
    value=state()
    description='error reports a definite rejected outcome with no order applied.'
    value.tools['Finish']['function']['description']+=' '+description
    value.tools['Finish']['function']['result_contract']={'quote':description,'refusal_path':['error']}
    observe(value,record(currency='credits'))
    observe(value,{'error':{'code':'out_of_stock'}},2,'Finish',{'mode':'buy','id':'a','quantity':1})
    keep('F4.actual_contract_unflagged_error',value.action_outcomes['2']['effect'],'refused')
    for variant in ['flagged','unflagged','declared_unflagged']:
        class ErrorWorld(CartWorld):
            def respond(self,envelope):
                result=super().respond(envelope)
                if variant!='flagged' and isinstance(result['observation'],dict) and result['observation'].get('error'):
                    result['observation'].pop('recoverable',None)
                    self.responses[-1]=copy.deepcopy(result)
                return result
        world=ErrorWorld('purchase_rejection')
        if variant=='declared_unflagged':
            descriptor=next(t['function'] for t in world.tools if t['function']['name']=='Finish')
            descriptor['description']+=' '+description
            descriptor['result_contract']={'quote':description,'refusal_path':['error']}
        result=run(world)
        keep('F4.entrypoint:'+variant,public(result))
        assert bool(result['purchases'])==(variant!='unflagged')


def quantity_and_tf6():
    path=ROOT.parents[1]/'public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json'
    fixture=json.loads(path.read_text())['episode'];policy=fixture['bootstrap']['policy_view']
    catalog=m.ToolCatalog(policy['tools'])
    keep('F5.TF6_schema_and_provenance',{'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'provenance':fixture['provenance'],'tools':{t['function']['name']:{'description':t['function']['description'],'required':t['function']['parameters'].get('required',[]),'properties':list(t['function']['parameters'].get('properties',{}))} for t in policy['tools']},'catalog_roles':catalog.roles})
    # Directly bind only the actual no-quantity interface; the syntactic guard
    # rejects before requiring any fabricated record shape or model answer.
    value=m.LivePlan(policy['query'],copy.deepcopy(policy['tools']),'mixed_adaptive')
    role={'tool':'add_to_cart','role':'cart_add','id_path':['product_id'],'sku_path':['sku']}
    value.plan={'roles':[role],'expected_quantities':{'1':1}}
    keep('F5.actual_no_quantity_add_guard',list(value.guard('add_to_cart',{'product_id':'p','sku':'s'},steps_left=20)))
    for wording in ['Order one listing.','Place an order for one listing.','Purchase a single listing and finish.','Order the listing (one unit)']:
        value=state()
        value.tools['Finish']['function']['description']=wording
        role={'tool':'Finish','role':'buy','id_path':['id']}
        lines=value.terminal_lines({'id':'a'},role)
        keep('F5.one_unit_description:'+wording,len(lines))
    # An empty cart is not inevitable in every quantity-less order interface:
    # a real verified cart is the explicit quantity scope for cart-based order.
    value=state()
    observe(value,record(currency='credits'))
    value.cart=[m.CartLine('a','',1,'1')];value.cart_dirty=False;value.process_dirty=False
    keep('F5.cart_based_terminal_uses_actual_quantity',len(value.terminal_lines({}, {'tool':'Finish','role':'buy'})),1)


def phase_stock_roles_length():
    for phase in ['approval','selection','initial']:
        duty=approval(applies_to='buy',phase=phase)
        value=state(procedures=[duty])
        observe(value,record(currency='credits'))
        args={'message':'May I buy this exact cart?'}
        value.apply({'procedure_actions':[{'identifier':'approval','tool_name':'AskShopper','args':args,'lines':[{'id':'a','quantity':1,'item':'1'}]}]},1)
        keep('F6.cartless_phase:'+phase,list(value.guard('AskShopper',args,steps_left=20)))
    for text in ['in_stock','In stock (12 units)','yes','Available now','Only 2 left','In stock']:
        fact=m._stock_fact(text)
        engine=m.StrategyEngine('mixed_adaptive')
        engine.set_requirements([m.Constraint('@stock',True)])
        engine.upsert_candidate('a',{},in_stock=fact)
        eq=engine.evaluate(('a','')).status
        engine.set_requirements([m.Constraint('@stock',1,op='ge')])
        ge=engine.evaluate(('a','')).status
        engine.set_requirements([])
        gate=engine.preview_cart([m.CartLine('a','',1,'1')],expected_quantities={'1':1}).status
        keep('F7.stock:'+text,{'fact':fact,'stock_eq_true':eq,'stock_ge_1':ge,'actual_quantity_gate':gate})
    for description in ['Contact the shopper with a question.','Reply to the user.','Talk to the customer.','Send text to the shopper.','Send a short note to the buyer.','Send a message to the shopper.']:
        contract=tool('Relay',description,{'text':{'type':'string'}},['text'])
        keep('F8.role:'+description,m.ToolCatalog([contract]).roles['Relay'])
    for length in [100,200]:
      for title in ['Red widget', 'Red widget with a substantially longer observed descriptive catalog title']:
        value=state(query='Buy one red widget, spend at most 100 credits. Ask for approval before buying.',item_intents=[{'item':'1','kind':'widget','generic':False,'source_id':'query','quote':'widget'}],procedures=[approval(applies_to='buy')])
        value.tools['AskShopper']['function']['parameters']['properties']['message']['maxLength']=length
        observe(value,record(title=title,currency='credits'))
        value.apply({'evidence_questions':[{'kind':'membership_approval','id':'a','item':'1','procedure_id':'approval','tool_name':'AskShopper','args':{'message':''},'message_path':['message']}]},1)
        keep('F9.combined_max_length:'+str(length)+':'+title,{'work_count':len(value.work),'diagnostics':value.advisory_diagnostics,'messages':[r['args']['message'] for r in value.work]})
    for reply in ['LED only.','LED only. I would prefer a long cable too.']:
        query='Buy one red item, at most 100 credits.'
        value=state(query)
        observe(value,record(currency='credits',attributes={'color':'red','technology':'LED','cable':'short'}))
        observe(value,reply,2,'AskShopper',{'message':'Which technology do you require?'})
        value.apply({'requirements':[requirement(id='technology',field='technology',value='LED',source_id='2',quote='LED only.')]},2)
        keep('F10.reply_scope:'+reply,{'installed':'technology' in value.requirements,'pending':list(value.pending_revisions)})


def low_probes():
    policy=m.InferenceModelPolicy()
    policy.override=policy.SPECIALIST
    keep('Low.sonnet_pin_initial_models',policy.candidates('planner',finishing=False))
    policy.specialist_calls=2
    keep('Low.sonnet_pin_two_calls_models',policy.candidates('planner',finishing=False),[])
    world=CartWorld()
    world.choose=lambda:('FindItems',{'query':''})
    result=run(world)
    details=public(result)
    requests=result['requests']
    details['identical_searches']=sum(c['name']=='FindItems' for c in world.calls)
    details['planner_calls_per_step']=details['planner_calls']/details['steps'] if details['steps'] else None
    details['request_bytes']={'min':min(len(json.dumps(r,ensure_ascii=False).encode()) for r in requests),'max':max(len(json.dumps(r,ensure_ascii=False).encode()) for r in requests)}
    keep('Low.repeated_reads_and_payload',details)


def main():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==EXPECTED
    clause_probes();polarity_probes();revision_probes();outcome_probes();quantity_and_tf6();phase_stock_roles_length();low_probes()
    return {'target':str(SOURCE.relative_to(ROOT)),'sha256':EXPECTED,'probe_cases':len(ROWS),'cases':ROWS,'limits':['Independent reproductions; uncommitted review5 scripts were unavailable.','Scripted observations do not measure model quality, hidden-task prevalence or live performance.']}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    encoded=(json.dumps(main(),indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode()
    output=Path(__file__).with_suffix('.json')
    if args.check:
        assert output.read_bytes()==encoded,'saved probe evidence differs'
        print(json.dumps({'matched':True,'probe_cases':len(ROWS),'sha256':hashlib.sha256(encoded).hexdigest()}))
    else:
        output.write_bytes(encoded)
        print(json.dumps({'saved':str(output.relative_to(ROOT)),'probe_cases':len(ROWS),'sha256':hashlib.sha256(encoded).hexdigest()}))
