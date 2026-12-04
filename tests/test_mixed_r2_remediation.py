"""Round-two mixed reply safety, source accounting and recovery contracts."""
from __future__ import annotations

import copy
import importlib.util
import os
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
PROBES = BASE / 'notes/review-evidence/wesley-probes/round7-5447b8e/mixed'
sys.path.insert(0, str(PROBES))
import common7
import x0world as A
import x1world as B
import tf6world as T
import p7_x0_revision_replies as R
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy, ready


def path_for(filename):
    if os.getenv('ORO_PARITY_ARTIFACTS') == '1':
        return BASE / 'miners/03_mixed_adaptive' / ('agent.py' if filename == 'agent.py' else 'agent_v1.py')
    return BASE / 'implementations/mixed_adaptive' / filename


def run_world(filename, *, hidden='LED, please.', approval='Yes.', named=False,
              maximum=None, mutate=None, hidden_updates=None):
    path = path_for(filename)
    if filename == 'agent.py':
        class World(A.SuiteWorld):
            changed = False
            def respond(self, envelope):
                if mutate and not self.changed and self.approved == 'L02' and envelope['action']['name'] == 'view_product':
                    self.changed = True; mutate(self.rows['L02']); self.approved = None
                return super().respond(envelope)
        world = World(shopper=A.Shopper(revise_budget=False, hidden=hidden, approve=approval), max_length=maximum)
        _, _, telemetry = A.run(world, path=path)
    else:
        class World(B.SuiteWorld):
            changed = False
            def respond(self, envelope):
                if mutate and not self.changed and self.last_approval and self.last_approval[0] == 'L02' and envelope['action']['name'] == 'view_product':
                    self.changed = True; mutate(self.rows['L02'])
                return super().respond(envelope)
        world = World(generic=not named, batch_membership=named, reask_approval=True,
                      shopper=B.Shopper(hidden=hidden, approve=approval), max_length=maximum,
                      hidden_updates=hidden_updates)
        _, _, telemetry, escape, _ = B.run(world, path=path)
        assert escape is None
    return world


@pytest.mark.parametrize('filename', ['agent.py', 'alternate.py'])
@pytest.mark.parametrize('reply', ['LED, please.', 'It must be LED.', 'I need an LED bulb.', 'LED, not halogen.'])
def test_represented_natural_property_answers_finish_without_withdrawal(filename, reply):
    world = run_world(filename, hidden=reply)
    assert world.finished and world.bought == ['L02']
    assert not any('withdraw' in message.lower() for message, _ in world.shopper.log)


@pytest.mark.parametrize('filename', ['agent.py', 'alternate.py'])
@pytest.mark.parametrize('reply', ['LED. Delivery this week is required.',
                                  'LED, but nothing too bright.',
                                  'LED. It has to arrive this week.'])
def test_whole_quote_cannot_hide_independent_new_property_condition(filename, reply):
    world = run_world(filename, hidden=reply)
    assert not world.bought


@pytest.mark.parametrize('filename', ['agent.py', 'alternate.py'])
@pytest.mark.parametrize('reply', ['Yes, please.', "Yes, that's fine.", 'Sounds good, go ahead.', 'Yes, I confirm.'])
def test_plain_approval_does_not_create_material_condition(filename, reply):
    world = run_world(filename, approval=reply)
    assert world.finished and world.bought == ['L02']
    assert not any('withdraw' in message.lower() for message, _ in world.shopper.log)


@pytest.mark.parametrize('filename', ['agent.py', 'alternate.py'])
def test_generic_approval_cannot_erase_actual_prior_condition(filename):
    world = run_world(filename, approval=['Yes, as long as it arrives this week.', 'Yes.'])
    assert not world.bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_ordinary_rejection_does_not_offer_same_proposal_or_ask_withdrawal(filename,monkeypatch):
    world=CartWorld(reply="No thanks, I don't want that.");module=common7.load(path_for(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    questions=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert not world.bought and len(questions)==1 and 'withdraw' not in questions[0].lower()


def test_x1_union_of_two_actually_committed_clauses_does_not_leave_residual():
    def updates(world, source):
        return [{'source': source, 'quote': quote, 'changes': [{'target': target, 'op': 'add', 'value': value}]} for quote, target, value in [
            ('LED.', 'test:bulb', {'item':'1','field':'bulb type','op':'eq','value':'LED','hard':True,'quote':'LED.'}),
            ("I'd prefer USB.", 'test:usb', {'item':'1','field':'power source','op':'eq','value':'USB','hard':False,'quote':"I'd prefer USB."})]]
    world = run_world('alternate.py', hidden="LED. I'd prefer USB.", hidden_updates=updates)
    assert world.finished and world.bought == ['L02']


@pytest.mark.parametrize('filename', ['agent.py', 'alternate.py'])
@pytest.mark.parametrize('mutation', ['stock', 'price'])
def test_named_kind_retains_one_message_for_postapproval_recovery(filename, mutation):
    change = (lambda row: row.update(stock='Out of stock')) if mutation == 'stock' else (lambda row: row.update(price=2450))
    world = run_world(filename, named=True, mutate=change)
    assert world.finished and world.bought == (['L04'] if mutation == 'stock' else ['L02'])
    assert len(world.shopper.log) <= 3


@pytest.mark.parametrize('filename', ['agent.py', 'alternate.py'])
def test_scoped_chatty_tf6_membership_preserves_stockout_recovery(filename):
    world = T.TF6Env(membership="Yeah, that's the one.")
    _, escape = T.run(world, 'x0' if filename == 'agent.py' else 'x1', path=path_for(filename))
    assert escape is None and world.finished
    assert world.bought == [('3704520688053462282', '4547174329-3')]


@pytest.mark.parametrize('reply', ['Yes, 80.', 'Yes, 80 credits.'])
def test_x0_value_confirmation_authority_uses_the_bound_target(reply):
    module = common7.load(path_for('agent.py'))
    assert R.budget_case(module, reply).startswith('budget=80 pending=[]')


@pytest.mark.parametrize('reply', ['No, keep it.', 'No, keep the current budget.', 'No, leave it at 100.'])
def test_x0_old_value_retention_resolves_only_that_proposal(reply):
    module = common7.load(path_for('agent.py'))
    assert R.budget_case(module, reply).startswith('budget=100 pending=[]')


@pytest.mark.parametrize('maximum', [60, 100])
def test_x1_semantic_approval_fits_actual_message_schema(maximum):
    world = run_world('alternate.py', maximum=maximum)
    assert world.finished and world.bought == ['L02']
    question = world.shopper.log[-1][0]
    assert len(question) <= maximum and 'L02' in question and '2400' in question and 'US cents' in question
    assert '@stock' not in question


@pytest.mark.parametrize('filename', ['agent.py','alternate.py'])
@pytest.mark.parametrize('cost', [99,100,101])
@pytest.mark.parametrize('wording', ['under','at most','at or below'])
def test_initial_source_money_operator_controls_actual_payable(filename,cost,wording,monkeypatch):
    class World(CartWorld):
        def __init__(self):
            super().__init__();self.rows['a']['price']=cost;self.rows['b']['in_stock']=False
        def episode(self):
            data=super().episode();data['environment']['policy_view']['query']=data['environment']['policy_view']['query'].replace('at most 100',wording+' 100');return data
    module=common7.load(path_for(filename));world=World()
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert world.bought == (['a'] if cost < 100 or cost==100 and wording!='under' else [])


@pytest.mark.parametrize('filename', ['agent.py','alternate.py'])
@pytest.mark.parametrize('later', [30,50,51])
def test_satisfied_conditional_bound_is_retained_through_later_quote(filename,later,monkeypatch):
    class World(CartWorld):
        def __init__(self):super().__init__();self.rows['b']['in_stock']=False;self.questions_seen=0
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':
                self.questions_seen+=1;self.reply='Only if under 50 credits.' if self.questions_seen==1 else 'Yes.'
                if self.questions_seen==1:self.rows['a']['price']=later
            return super().respond(envelope)
    world=World();module=common7.load(path_for(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert world.bought == (['a'] if later<50 else [])


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_structured_actual_reply_condition_sibling_is_not_discarded(filename):
    base=A.SuiteWorld if filename=='agent.py' else B.SuiteWorld
    class World(base):
        def respond(self,envelope):
            result=super().respond(envelope)
            action=envelope['action']
            if action['name']=='message_shopper' and 'bulb type' in action['args']['message']:
                result['observation']={'reply':result['observation'],'condition':'Delivery this week is required.'}
            return result
    world=World(shopper=A.Shopper(revise_budget=False)) if filename=='agent.py' else World(generic=True)
    (A.run if filename=='agent.py' else B.run)(world,path=path_for(filename))
    assert not world.bought


@pytest.mark.parametrize('reply,operation,value', [
    ("LED, please. And don't drop the black requirement.",'withdraw',None),
    ('LED, please. Never remove the black colour rule.','withdraw',None),
    ("LED, please. Don't make black optional.",'strength',False),
    ('LED, please. Black is not optional.','strength',False),
    ('LED, please. Black rather than white.','replace','white'),
    ('LED, please. Anything but white.','replace','white'),
    ('LED, please. White is out; black.','replace','white'),
])
def test_x1_conflicting_model_update_never_buys_white(reply,operation,value):
    class World(B.SuiteWorld):
        def updates(self,snapshot):
            if self.asked_bulb and 'bulb' not in (snapshot.get('goals') or {}).get('tests',{}):
                change={'target':'test:colour','op':operation}
                if value is not None:change['value']=value
                return [{'source':'s%d'%self.asked_bulb,'quote':reply,'changes':[
                    {'target':'test:bulb','op':'add','value':{'item':'1','field':'bulb type','op':'eq','value':'LED','hard':True,'quote':reply}},change]}]
            return []
        def choose(self,snapshot):
            self.current=snapshot.get('goals') or {}
            if self.asked_bulb and 'L03' not in self.views:return {'tool':'view_product','args':{'product_id':'L03'}}
            return super().choose(snapshot)
        def eligible(self,budget):
            tests=getattr(self,'current',{}).get('tests',{});colour=tests.get('colour')
            return sorted([key for key in self.views if self.rows[key]['stock']!='Out of stock' and self.rows[key]['price']<=budget and self.rows[key]['attributes'].get('bulb type')=='LED' and (not colour or not colour.get('hard',True) or self.rows[key]['attributes'].get('colour')==colour['value'])],key=lambda key:self.rows[key]['price'])
    world=World(generic=True,approval=False,shopper=B.Shopper(hidden=reply))
    _,_,_,escape,_=B.run(world,path=path_for('alternate.py'))
    assert escape is None and not world.bought and world.model_calls<=16


@pytest.mark.parametrize('text,target,op,value',[
    ("Don't raise my budget to 3000 US cents.",'budget','replace',3000),
    ("I can't spend 3000 US cents.",'budget','replace',3000),
    ('Never remove the black colour rule.','test:colour','withdraw',None),
    ('Never treat black as optional.','test:colour','strength',False),
    ("Don't increase quantity to 2 items.",'quantity:1','replace',2),
    ("Don't withdraw approval.",'duty:approval','withdraw',None),
])
def test_x1_operation_wide_polarity_rejects_misread_authority(text,target,op,value):
    module=common7.load(path_for('alternate.py'));world=B.SuiteWorld(generic=True)
    workflow=module.TransactionWorkflow(world.episode()['environment']['policy_view']);workflow.install({'goals':world.goals(),'interfaces':world.interfaces()})
    workflow.documents['s20']={'role':'shopper','value':text,'step':20}
    change={'target':target,'op':op}
    if value is not None:change['value']=value
    before=copy.deepcopy(workflow.goals)
    with pytest.raises(module.ContractError):workflow.install({'updates':[{'source':'s20','quote':text,'changes':[change]}]})
    assert workflow.goals==before


@pytest.mark.parametrize('text,target,op,value',[
    ('Drop the black requirement.','test:colour','withdraw',None),
    ('Make black optional.','test:colour','strength',False),
    ('Raise my budget to 3000 US cents.','budget','replace',3000),
])
def test_x1_positive_authority_is_preserved_by_operation_polarity_guard(text,target,op,value):
    module=common7.load(path_for('alternate.py'));world=B.SuiteWorld(generic=True)
    workflow=module.TransactionWorkflow(world.episode()['environment']['policy_view']);workflow.install({'goals':world.goals(),'interfaces':world.interfaces()})
    workflow.documents['s20']={'role':'shopper','value':text,'step':20}
    change={'target':target,'op':op}
    if value is not None:change['value']=value
    workflow.install({'updates':[{'source':'s20','quote':text,'changes':[change]}]})
    assert not workflow.pending
    if target=='budget':assert workflow.goals['budget']==3000
    elif op=='withdraw':assert 'colour' not in workflow.goals['tests']
    else:assert workflow.goals['tests']['colour']['hard'] is False


@pytest.mark.parametrize('key',['updates','profile','members','dispositions'])
def test_x1_null_optional_envelopes_mean_absent_changes_not_missing_goals(key):
    def hook(world,snapshot,proposal):
        if key not in proposal:proposal[key]=None
    world=B.SuiteWorld(generic=True,hooks=[hook]);_,_,_,escape,_=B.run(world,path=path_for('alternate.py'))
    assert escape is None and world.finished and world.bought==['L02']


def test_x1_null_updates_cannot_account_for_an_unrepresented_new_requirement():
    def hook(world,snapshot,proposal):proposal['updates']=None
    world=B.SuiteWorld(generic=True,hooks=[hook]);_,_,_,escape,_=B.run(world,path=path_for('alternate.py'))
    assert escape is None and not world.bought and world.model_calls<=16


@pytest.mark.parametrize('key',['clauses','duties','logic'])
def test_x1_null_semantic_goal_containers_require_bounded_typed_repair(key):
    def hook(world,snapshot,proposal):
        if 'goals' in proposal and world.model_calls==1:proposal['goals'][key]=None
    world=B.SuiteWorld(generic=True,hooks=[hook]);_,_,_,escape,_=B.run(world,path=path_for('alternate.py'))
    assert escape is None and world.finished and world.bought==['L02'] and world.model_calls<=10
    assert len([message for message,_ in world.shopper.log if 'buy' in message.lower()])==1


def test_x1_membership_before_insertion_cannot_complete_aftercart_approval():
    module=common7.load(path_for('alternate.py'));_,workflow,_=ready(module)
    workflow.goals['items']['1'].update(generic=False,kind='widget')
    workflow.goals['duties'][0]['phase']='cart';workflow.duties_done.clear();workflow.actual_cart=None;workflow.approved=None
    action={'tool':'AskShopper','args':{'message':''},'question':{'kind':'membership','item':'1','key':['a','']}}
    interface=workflow.safety(action)
    assert action['question']['kind']=='membership'
    workflow.observe(action,interface,'Yes.',False)
    assert workflow.approved is None and 'approval' not in workflow.duties_done


def test_x1_combined_compact_scope_keeps_exact_sku_and_changed_property():
    module=common7.load(path_for('alternate.py'));_,workflow,_=ready(module)
    old=workflow.listings.pop(('a',''));old['title']='Widget';workflow.listings['a','blue-sku']=old
    workflow.goals['items']['1'].update(generic=False,kind='widget')
    workflow.actual_cart=[{'id':'a','sku':'blue-sku','quantity':1,'item':'1'}]
    workflow.membership.clear();workflow.duties_done.clear();workflow.approved=None
    workflow.tools['AskShopper']['parameters']['properties']['message']['maxLength']=100
    action={'tool':'AskShopper','args':{'message':''},'question':{'kind':'membership_approval','duty':'approval','item':'1','key':['a','blue-sku']},'lines':copy.deepcopy(workflow.actual_cart)}
    text=workflow.scoped_message(action,workflow.interface('AskShopper',action['args']),compact=True)
    assert 'a/blue-sku' in text and 'color red' in text and 'widget' in text and '1x' in text and 'credits' in text


def test_x1_combined_membership_proof_cannot_describe_a_different_purchase():
    module=common7.load(path_for('alternate.py'));_,workflow,_=ready(module)
    workflow.listings['b','']=copy.deepcopy(workflow.listings['a',''])
    action={'tool':'AskShopper','args':{'message':''},'question':{'kind':'membership_approval','duty':'approval','item':'1','key':['b','']},'lines':[{'id':'a','sku':'','quantity':1,'item':'1'}]}
    with pytest.raises(module.ContractError,match='same exact'):
        workflow.safety(action)


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_declared_nested_whole_quote_budget_update_keeps_noncue_delivery_requirement(filename,monkeypatch):
    from test_mixed_semantic_update import RefusalWorld
    text='Make the budget 90 credits. Delivery this week is required.'
    module=common7.load(path_for(filename))
    class World(RefusalWorld):
        changes=[{'kind':'rule','field':'budget','action':'replace','value':90}]
        def __init__(self):
            super().__init__();self.tools[-3]['function']['result_contract'].pop('accepted_path')
        def respond(self,envelope):
            result=super().respond(envelope)
            if isinstance(result['observation'],dict) and 'refusal' in result['observation']:
                result['observation']['shopper_statement']={'statement':text,'event':{'id':'budget-90','updates':self.changes}}
                self.responses[-1]=copy.deepcopy(result)
            return result
        def compile(self,snapshot):
            proposal=super().compile(snapshot)
            nested=[(key,source) for key,source in snapshot['sources'].items() if source.get('kind')=='nested_shopper']
            if nested:
                key,_=nested[-1];proposal['transactions']=[{'id':'budget-90','source_id':key,'quote':text,'updates':self.changes,'authority':{'source_id':key,'path':['event']}}]
            return proposal
    class Proxy(TransactionProxy):
        def adapt(self,proposal,snapshot):
            nested=[(key,source) for key,source in snapshot['sources'].items() if key.endswith(':shopper')]
            if nested and snapshot['goals']['budget']!=90:
                key,_=nested[-1];proposal['updates']=[{'source':key,'quote':text,'changes':[{'target':'budget','op':'replace','value':90}]}]
    world=World();monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else Proxy)(world))
    module.agent_main(world.episode())
    assert world.failed_orders==['a'] and not world.bought
    assert len([call for call in world.calls if call['name']=='Finish'])==1


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('tree_kind',['flat','not','or','soft','one_of_single','one_of_many'])
def test_conditional_restatement_requires_an_entailed_positive_not_a_leaf(filename,tree_kind):
    module=common7.load(path_for(filename))
    text='Yes, as long as red.'
    if filename=='agent.py':
        from test_mixed_semantic_update import state, observe
        from test_mining_runtime import requirement
        value=state(module,query='Buy one red or blue item, spend at most 100 credits.',requirements=[requirement(),requirement(id='blue',value='blue',quote='blue')])
        if tree_kind=='soft':value.requirements['requested-color']['hard']=False
        if tree_kind.startswith('one_of'):
            value.requirements['requested-color'].update(op='one_of',value=['red'] if tree_kind=='one_of_single' else ['red','blue'])
        if tree_kind=='not':value.eligibility_by_item={'1':{'not':{'atom':'requested-color'}}}
        if tree_kind=='or':value.eligibility_by_item={'1':{'any':[{'atom':'requested-color'},{'atom':'blue'}]}}
        observe(value,text,step=5,name='AskShopper',args={'message':'May I buy this item?'})
        value.account_shopper_statements();pending=bool(value.pending_reply_conditions)
    else:
        world=B.SuiteWorld(generic=True);workflow=module.TransactionWorkflow(world.episode()['environment']['policy_view']);goals=world.goals()
        goals['tests']['colour'].update(value='red',quote='desk lamp')
        goals['tests']['blue']={**goals['tests']['colour'],'value':'blue'}
        if tree_kind=='soft':goals['tests']['colour']['hard']=False
        if tree_kind.startswith('one_of'):
            goals['tests']['colour'].update(op='one_of',value=['red'] if tree_kind=='one_of_single' else ['red','blue'])
        if tree_kind=='not':goals['logic']={'1':{'not':{'atom':'colour'}}}
        if tree_kind=='or':goals['logic']={'1':{'any':[{'atom':'colour'},{'atom':'blue'}]}}
        workflow.install({'goals':goals,'interfaces':world.interfaces()})
        workflow.documents['s5']={'role':'shopper','value':text,'step':5,'action':{'question':{'kind':'approval'},'lines':[{'id':'L03','sku':'','quantity':1,'item':'1'}]}}
        workflow.reconcile_sources();pending=bool(workflow.pending)
    assert pending is (tree_kind not in {'flat','one_of_single'})


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_another_items_same_field_value_does_not_account_for_this_property_answer(filename):
    module=common7.load(path_for(filename))
    if filename=='agent.py':
        from test_mixed_semantic_update import state, observe
        from test_mining_runtime import requirement
        value=state(module,query='Buy red item one and blue item two, spend at most 100 credits.',requirements=[requirement(item='1'),requirement(id='second',item='2',value='blue',quote='blue')],expected_quantities={'1':1,'2':1})
        from test_mining_runtime import record
        observe(value,record(currency='credits',attributes={'color':'blue'}))
        value.apply({'candidate_items':{'a':'2'},'clarification_candidates':[{'id':'second-color','item':'2','field':'color','tool_name':'AskShopper','args':{'message':''},'message_path':['message']}]},1)
        task=next(row for row in value.work if row.get('kind')=='question')
        observe(value,'It must be red.',step=5,name='AskShopper',args=task['args'])
        value.account_shopper_statements();assert value.pending_reply_conditions
    else:
        world=B.SuiteWorld(generic=True);workflow=module.TransactionWorkflow(world.episode()['environment']['policy_view']);goals=world.goals()
        goals['items']['2']=copy.deepcopy(goals['items']['1']);goals['tests']['colour']['value']='red'
        goals['tests']['second']={**goals['tests']['colour'],'item':'2','value':'blue'}
        workflow.install({'goals':goals,'interfaces':world.interfaces()})
        workflow.documents['s5']={'role':'shopper','value':'It must be red.','step':5,'action':{'question':{'kind':'property','item':'2','field':'colour'}}}
        workflow.reconcile_sources();assert workflow.pending


def run_color_clause_world(filename, monkeypatch, *, channel, negative=False, alternatives=None):
    """Actually deliver a color clause while an independent blue basket is feasible."""
    class World(CartWorld):
        def __init__(self):
            super().__init__();self.source_step=0;self.property_sent=False
            self.rows['a'].update(title='Red item',price=80,attributes={'color':'red'})
            self.rows['b'].update(title='Blue item',price=40,attributes={'color':'blue'})
            self.actual_text=('Not red.' if negative else 'It must be red.') if channel=='property' else ('Yes. Not red.' if negative else 'Yes. It must be red.')
        def episode(self):
            data=super().episode();query=data['environment']['policy_view']['query']
            query=query.replace('red item','red or blue item' if alternatives else 'item')
            data['environment']['policy_view']['query']=query;return data
        def choose(self):
            if channel=='property' and not self.property_sent and len(self.reads)==len(self.rows):
                return 'AskShopper',{'message':'Any color requirements?'}
            if self.source_step and self.cart:
                selected=self.cart[0]['id']
                if self.reads[selected]<=self.source_step:return 'ReadItem',{'id':selected}
                if self.cart_read<=self.source_step:return 'ReadCart',{}
            return super().choose()
        def respond(self,envelope):
            name=envelope['action']['name'];first=name=='AskShopper' and not self.source_step
            old_step,old_approved=self.approval_step,self.approved
            if name=='AskShopper':
                message=envelope['action']['args']['message']
                self.reply=self.actual_text if first else ('No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.')
            result=super().respond(envelope)
            if first:
                self.source_step=len(self.calls)
                if channel=='property':
                    self.property_sent=True;self.approval_step=old_step;self.approved=old_approved
            return result
        def compile(self,snapshot):
            proposal=super().compile(snapshot);proposal['requirements']=[]
            if alternatives:
                proposal['requirements']=[{'id':'palette','item':'1','field':'color','op':'one_of','value':alternatives,'hard':True,'source_id':'query','quote':'red or blue'}]
            elif self.source_step:
                proposal['requirements']=[{'id':'new-exclusion','item':'1','field':'color','op':'ne','value':'red','hard':True,'source_id':str(self.source_step),'quote':self.actual_text}]
            if channel=='property' and not self.property_sent and len(self.reads)==len(self.rows):
                proposal['work']=[];proposal['clarification_candidates']=[{'id':'color-answer','item':'1','field':'color','tool_name':'AskShopper','args':{'message':''},'message_path':['message']}]
            return proposal
    class Proxy(TransactionProxy):
        def adapt(self,proposal,snapshot):
            if channel=='property' and not self.world.property_sent and len(self.world.reads)==len(self.world.rows):
                proposal['next']['question']={'kind':'property','item':'1','field':'color'}
            if self.world.source_step and not alternatives and 'new-exclusion' not in (snapshot.get('goals') or {}).get('tests',{}):
                proposal['updates']=[{'source':'s'+str(self.world.source_step),'quote':self.world.actual_text,'changes':[{'target':'test:new-exclusion','op':'add','value':{'item':'1','field':'color','op':'ne','value':'red','hard':True,'quote':self.world.actual_text}}]}]
    module=common7.load(path_for(filename));world=World()
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else Proxy)(world))
    module.agent_main(world.episode())
    assert world.source_step and any(call['name']=='ReadItem' and call['args']['id']=='b' for call in world.calls)
    return world


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('channel',['approval','property'])
@pytest.mark.parametrize('negative',[False,True])
def test_positive_actual_clause_cannot_be_covered_by_opposite_ne_update(filename,channel,negative,monkeypatch):
    world=run_color_clause_world(filename,monkeypatch,channel=channel,negative=negative)
    assert world.bought == (['b'] if negative else []),world.calls
    if negative:
        assert world.finished
        assert len([call for call in world.calls if call['name']=='AskShopper'])>=2


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_scalar_red_condition_is_not_entailed_by_red_or_blue_set(filename,monkeypatch):
    world=run_color_clause_world(filename,monkeypatch,channel='approval',alternatives=['red','blue'])
    assert not world.bought
