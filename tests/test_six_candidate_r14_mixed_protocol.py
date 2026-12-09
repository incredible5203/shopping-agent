"""Additional R14 native boundary controls; frozen acceptance stays unchanged."""
from __future__ import annotations
import ast
import copy
from pathlib import Path
import subprocess
import pytest
from test_mixed_specialization_common import money_episode
from test_mixed_r12_remediation import test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules as refusal_episode
from test_six_candidate_r14_mixed_acceptance import PAIRS,ConditionalWorld,CurrentOfferWorld,execute
from test_mixed_r11_remediation import load
from test_mixed_r3_remediation import target


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('phrase',['around 30 credits','for about 30 credits','roughly 30 credits','approximately 30 credits'])
@pytest.mark.parametrize('answer,price,expected',[
    ('Somewhere between 25 and 34 credits, please.',33,True),
    ('Anywhere from 25 to 34 credits.',34,True),
    ('25-34 credits.',33,True),('Max 34 credits.',34,True),
    ('I can go up to 34 credits.',34,True),('Keep it under 34 credits.',34,False),
    ('between 25 and 34 TOKENS',33,False),
    ('between 25 and 34 credits, include a dock.',33,False),
])
def test_registered_precision_is_complete_literal_relation_not_purchase_consent(filename,name,phrase,answer,price,expected,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,answer,price=price,phrase=phrase,cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    if expected:assert len(questions)==2 and questions[-1][0].startswith('May I buy')


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('reply,expected',[("No, I'd like matte.",True),('No, I would like it in matte.',True),("No, I'd like matte. Include a cable.",False),('No, I would like glossy.',False)])
def test_refusal_provides_exact_retained_observed_value_not_sibling_waiver(filename,name,reply,expected,monkeypatch):
    refusal_episode(filename,name,reply,expected,monkeypatch)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['; otherwise do not buy anything',', otherwise do not buy anything','. Otherwise, do not buy anything','. Thanks! Otherwise, do not buy anything','; first notify me before buying','; include a dock'])
def test_retention_and_conditional_continuations_remain_owned(filename,name,tail,monkeypatch):
    world=ConditionalWorld('keep my budget and try a different colour'+tail)
    execute(world,filename,monkeypatch)
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('source',['If that exact offer is no longer available','In case that exact offer disappears','If that exact offer runs out'])
@pytest.mark.parametrize('loss',[False,True])
def test_source_bound_loss_antecedent_and_next_tier(filename,name,source,loss,monkeypatch):
    class World(ConditionalWorld):
        def __init__(self):
            super().__init__('keep my budget and try a different colour first',loss=loss)
            self.query=self.query.replace('If that exact offer disappears',source)
        def compile(self,snapshot):
            proposal=super().compile(snapshot);proposal['fallbacks'][0]['trigger']['quote']=source;return proposal
    world=World();execute(world,filename,monkeypatch)
    assert world.bought==['b' if loss else 'a'],world.calls


@pytest.mark.parametrize('description',[
    'Add one unit of the specified product to the basket.',
    'Put the given item in the cart. Each invocation adds 1 unit.',
])
def test_complete_cardinality_frames_are_target_bound(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':description,'parameters':{'properties':{'id':{'type':'string'}}}}}}
    assert state.single_unit_operation('Put')


@pytest.mark.parametrize('description',[
    'Add one unit of every product to the basket.',
    'Add one unit of the given variant to the basket and purchase it.',
    'Put the given item in the cart. Each invocation adds 2 units.',
    'Add a variant to the cart. Returns the cart after inserting two extra units.',
])
def test_single_unit_grammar_never_certifies_extra_scope_or_mutation(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':description,'parameters':{'properties':{}}}}}
    assert not state.single_unit_operation('Put')


def test_event_metadata_never_becomes_a_product_field():
    module=load('agent.py')
    observed={'id':'p','title':'Item','attributes':{'axis':'left'},'market_event':{'contract_version':'not-a-product-field','kind':'offer_revision','target':{'product_id':'p','sku':'v'},'new_price':61}}
    products=module._products(observed,full=True,source='Read',context_id='p')
    assert len(products)==1 and products[0].attributes=={'axis':'left'}


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('extra',[{'id':'receipt-73','code':'availability-notice'},{'product_id':'b'},{'sku':'different'}])
def test_nested_physical_target_separates_receipt_id_from_conflicting_product_scope(filename,name,extra,monkeypatch):
    class World(ConditionalWorld):
        def __init__(self):super().__init__('try another colour',loss=True)
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='AddToCart' and envelope['action']['args']['id']=='a':
                result['observation']['market_event'].update(extra)
                # The event, not an accidentally duplicated cart stock field,
                # supplies the actual current selected-loss observation.
                result['observation']['cart'][0].pop('in_stock',None)
                if 'id' not in extra:
                    # The conflicting event is dishonest about actual stock;
                    # a later truthful read must not justify the false loss.
                    self.rows['a']['in_stock']=5;self.known['a']['in_stock']=False
                self.responses[-1]=copy.deepcopy(result)
            return result
    world=World();execute(world,filename,monkeypatch)
    if 'id' in extra:assert world.bought==['b'],world.calls
    else:assert 'b' not in world.bought,world.calls


def test_workflow_event_receipts_do_not_create_scope_or_renew_old_loss():
    module=load('alternate.py');state=module.TransactionWorkflow.__new__(module.TransactionWorkflow);state.step=5
    event={'kind':'stockout','target':{'product_id':'p','sku':'v'},'id':'event-17','code':'notice','revision':2,'in_stock_after':False}
    assert state.event_owner(event)==('p','v',True)
    state.step=6
    assert state.event_owner(event)==('p','v',False)
    assert state.event_owner({**event,'id':'event-18','revision':1})==('p','v',False)
    assert state.event_owner({'kind':'stockout','id':'event-19','target':{}})==(None,None,False)
    assert state.event_owner({**event,'product_id':'q'})==(None,None,False)
    for bad in [
        {'kind':'stockout','id':'p','code':'notice','in_stock_after':False},
        {'kind':'stockout','id':'receipt-other','code':'notice','in_stock_after':False},
        {**event,'target':{'product_id':'p','id':'q','sku':'v'}},
        {**event,'target':{'product_id':'p','sku':True}},
        {**event,'target':{'product_id':'p','sku':'True'},'sku':True},
    ]:assert state.event_owner(bad)==(None,None,False)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('receipt',['a','receipt-not-a-product'])
def test_receipt_only_id_never_becomes_a_physical_target_or_an_unrelated_proof(filename,name,receipt,monkeypatch):
    class World(ConditionalWorld):
        def __init__(self):super().__init__('try another colour');self.event_step=0
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='AddToCart' and envelope['action']['args']['id']=='a':
                self.event_step=len(self.calls);self.known['a']['in_stock']=False
                result['observation']['market_event']={'kind':'stockout','id':receipt,'code':'availability-notice','in_stock_after':False}
                self.responses[-1]=copy.deepcopy(result)
            return result
    world=World();execute(world,filename,monkeypatch)
    assert world.event_step and 'b' not in world.bought,world.calls
    if world.bought:
        assert world.bought==['a']
        assert any(index>world.event_step and row['name']=='ReadItem' and row['args']['id']=='a' for index,row in enumerate(world.calls,1)),world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('lost,planner_refresh',[(False,False),(True,False),(False,True),(True,True)])
def test_unknown_event_after_cart_capture_needs_subsequent_actual_stock_read(filename,name,lost,planner_refresh,monkeypatch):
    class World(CurrentOfferWorld):
        def __init__(self):super().__init__(30,'both');self.event_step=0;self.unsafe_attempts=[]
        def choose(self):
            if planner_refresh and self.event_step and self.reads.get('a',0)<=self.event_step:return 'ReadItem',{'id':'a'}
            return super().choose()
        def respond(self,envelope):
            action=envelope['action'];name=action['name']
            if name=='Finish':
                if self.reads.get('a',0)<=self.event_step:self.unsafe_attempts.append(copy.deepcopy(action))
                # Retain the actual stock-refusing backend, not a permissive
                # order oracle. Even an attempted stale purchase is forbidden.
                from test_mixed_r4_remediation import P
                return P.CartWorld.respond(self,envelope)
            result=super().respond(envelope)
            if name=='AddToCart':
                self.event_step=len(self.calls)
                if lost:self.rows['a']['in_stock']=False
                result['observation']['market_event']={'kind':'stockout','in_stock_after':False}
                # Cart/added stock true was captured BEFORE that event.
                self.responses[-1]=copy.deepcopy(result)
            return result
    world=World()
    def adapt(proposal,snapshot):
        if 'goals' in proposal:proposal['goals'].update(requires_quote=False,requires_cart=True,duties=[],budget=60)
    execute(world,filename,monkeypatch,adapt)
    assert world.event_step and not world.unsafe_attempts,(world.calls,world.unsafe_attempts)
    if lost:assert not world.bought
    elif planner_refresh:assert world.bought==['a'],world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('new_after_read',[False,True])
def test_identified_unknown_replay_does_not_renew_debt_but_a_new_receipt_does(filename,name,new_after_read,monkeypatch):
    class World(CurrentOfferWorld):
        def __init__(self):
            super().__init__(30,'both');self.event_step=0;self.second_event_step=0;self.unsafe_attempts=[]
        def choose(self):
            floor=self.second_event_step or self.event_step
            if floor and self.reads.get('a',0)<=floor:return 'ReadItem',{'id':'a'}
            return super().choose()
        def respond(self,envelope):
            action=envelope['action'];name=action['name']
            if name=='Finish':
                if self.reads.get('a',0)<=(self.second_event_step or self.event_step):self.unsafe_attempts.append(copy.deepcopy(action))
                from test_mixed_r4_remediation import P
                return P.CartWorld.respond(self,envelope)
            result=super().respond(envelope)
            if name=='AddToCart':self.event_step=len(self.calls)
            if self.event_step:
                if new_after_read and name=='ReadItem' and action['args']['id']=='a' and not self.second_event_step:
                    # The exact fresh row precedes a genuinely NEW unknown event.
                    self.second_event_step=len(self.calls);self.rows['a']['in_stock']=False
                receipt='receipt-two' if self.second_event_step else 'receipt-one'
                result['observation']['market_event']={'id':receipt,'kind':'stockout','in_stock_after':False}
                self.responses[-1]=copy.deepcopy(result)
            return result
    world=World()
    def adapt(proposal,snapshot):
        if 'goals' in proposal:proposal['goals'].update(requires_quote=False,requires_cart=True,duties=[],budget=60)
    execute(world,filename,monkeypatch,adapt)
    assert world.event_step and not world.unsafe_attempts,(world.calls,world.unsafe_attempts)
    if new_after_read:assert world.second_event_step and not world.bought,world.calls
    else:assert world.bought==['a'],world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
def test_frozen_policy_and_native_specialization_body_preserved(filename,name):
    current=target(filename).read_text()
    old=subprocess.check_output(['git','show','a6615fa:implementations/mixed_adaptive/'+filename],cwd=Path(__file__).resolve().parents[1],text=True)
    for key in ['InferenceModelPolicy']+(['schedule_observed_question'] if name=='X0' else ['choose_action','progress']):
        def node(text):return [ast.dump(row,include_attributes=False) for row in ast.walk(ast.parse(text)) if isinstance(row,(ast.ClassDef,ast.FunctionDef)) and row.name==key]
        # R18 plan section 5: only InferenceModelPolicy of a source authorised in model-policy-deltas.json may change
        # (checkpoint.py reports it); the native specialisation methods stay exactly preserved.
        authorised=key=='InferenceModelPolicy' and 'implementations/mixed_adaptive/'+filename in __import__('json').loads((Path(__file__).resolve().parents[1]/'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']
        # R19 plan decision D2 (user, December 8, 2026): X0's protected question scheduler is opened; another engine's
        # native method changes only through its own mechanism when a measurement shows the need. Either change is
        # accepted only as the exact current AST recorded in the R19 native-method-deltas.json.
        deltas=Path(__file__).resolve().parents[1]/'notes/six-candidate-r19-remediation/native-method-deltas.json'
        recorded={row['after_ast_sha256'] for row in (__import__('json').loads(deltas.read_text())['deltas'] if deltas.is_file() else [])
                  if row['source']=='implementations/mixed_adaptive/'+filename and row['method'].rsplit('.',1)[-1]==key}
        authorised=authorised or bool(node(current)) and all(__import__('hashlib').sha256(dump.encode()).hexdigest() in recorded for dump in node(current))
        assert node(old) and node(current) and (authorised or node(old)==node(current)),key
    assert len(current.encode())<900000
