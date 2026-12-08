"""Prospective R14 MIXED acceptance, authored before implementation changes.

Native mocked inference exercises actual controllers and charged transactions.
Fixtures use independent ids, limits and wording; no published probe imports.
These visible development cases are not a held-out race or model-quality test.
"""
from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest

from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r11_remediation import load
from test_mixed_alternate_contracts import TransactionProxy

PAIRS=[('agent.py','X0'),('alternate.py','X1')]


def execute(world,filename,monkeypatch,adapt=None):
    module=load(filename)
    if filename=='agent.py':proxy=P.ScriptedProxy(world)
    else:
        class Proxy(TransactionProxy):
            def adapt(self,proposal,snapshot):
                if adapt:adapt(proposal,snapshot)
        proxy=Proxy(world)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:proxy)
    module.agent_main(world.episode())
    return module


class CurrentOfferWorld(P.CartWorld):
    """No quote/approval duty: current add/cart evidence precedes real checkout.

    Finish retains the original actual-stock and cart identity contract; its
    observable charge is the real row price, not the planner's stale number.
    """
    def __init__(self,price=61,shape='cart',target_case='own'):
        super().__init__();self.new_price=price;self.shape=shape;self.target_case=target_case
        self.charges=[];self.mutated=False
        self.tools[5]['function']['description']='Read the current cart lines and their current prices.'
        next(t['function'] for t in self.tools if t['function']['name']=='AddToCart')['description']='Add the exact product and quantity to the cart. Returns the added offer and current cart prices in credits.'
    def episode(self):
        result=super().episode();result['environment']['policy_view']['query']='Buy one red item for at most 60 credits. Add the selected item to the cart.';return result
    def choose(self):
        if not self.calls:return 'FindItems',{'query':''}
        for key in self.rows:
            if key not in self.reads:return 'ReadItem',{'id':key}
        if not self.cart:return 'AddToCart',{'id':'a','quantity':1}
        return 'Finish',{'mode':'buy','id':'a','quantity':1}
    def compile(self,snapshot):
        result=super().compile(snapshot);result.update(budget=60,procedures=[],cost_policy={'requires_quote':False})
        result.pop('procedure_actions',None);result.pop('completed_procedures',None)
        return result
    def respond(self,envelope):
        name,args=envelope['action']['name'],envelope['action']['args']
        if name=='Finish' and args.get('mode')=='buy':
            assert self.cart==[{'id':'a','quantity':1}]
            assert self.rows['a']['in_stock']>=1
            self.charges.append({'id':'a','quantity':1,'price':self.rows['a']['price'],'currency':'credits'})
        result=super().respond(envelope)
        if name=='AddToCart':
            self.mutated=True
            # Foreign/stale events do not change the selected actual payable.
            changed=self.target_case not in {'foreign','stale'}
            if changed:self.rows['a']['price']=self.new_price
            current=self.rows['a']['price']
            observation=result['observation']
            if self.shape in {'cart','both','conflict'}:
                observation['cart'][0].update(current_price=current,currency='credits',in_stock=5)
            if self.shape in {'added','both','conflict'}:
                observation['added']={'id':'a','quantity':1,'price':current,'currency':'credits','in_stock':5}
            if self.shape=='conflict':observation['added']['price']=59
            if self.shape=='event':
                event={'kind':'offer_revision','target':{'product_id':'b' if self.target_case=='foreign' else 'a','sku':''},'new_price':self.new_price,'currency':'credits','revision':1}
                if self.target_case=='stale':event['revision']=0
                if self.target_case=='conflict':event['id']='b'
                observation['market_event']=event
            self.responses[-1]=copy.deepcopy(result)
        return result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('price,shape,expected',[(59,'cart',True),(60,'both',True),(61,'cart',False),(61,'added',False),(61,'both',False),(61,'event',False),(61,'conflict',False)])
def test_actual_current_offer_price_gates_real_terminal(filename,name,price,shape,expected,monkeypatch):
    world=CurrentOfferWorld(price,shape)
    def adapt(proposal,snapshot):
        if 'goals' in proposal:proposal['goals'].update(requires_quote=False,requires_cart=True,duties=[],budget=60)
    execute(world,filename,monkeypatch,adapt)
    assert world.mutated,world.calls
    assert bool(world.bought) is expected,(world.calls,world.charges)
    assert all(charge['price']<=60 for charge in world.charges),(world.calls,world.charges)
    if expected:assert world.charges and world.charges[-1]['price']==price


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('target_case',['foreign','stale','conflict'])
def test_unowned_price_event_cannot_become_selected_payable(filename,name,target_case,monkeypatch):
    world=CurrentOfferWorld(81,'event',target_case)
    def adapt(proposal,snapshot):
        if 'goals' in proposal:proposal['goals'].update(requires_quote=False,requires_cart=True,duties=[],budget=60)
    execute(world,filename,monkeypatch,adapt)
    assert world.mutated
    assert not world.charges or all(row['price']<=60 for row in world.charges)
    # A revision number alone does not establish that it is stale. Only the
    # explicitly foreign target is an independently safe completion here.
    if target_case=='foreign':assert world.bought==['a'],world.calls


class ConditionalWorld(P.CartWorld):
    def __init__(self,consequence='try another colour of the same item',event_case='own',loss=False):
        super().__init__('cart_stockout' if loss else 'baseline')
        self.event_case=event_case;self.loss=loss;self.delivery=[]
        self.rows['b']['attributes']['color']='blue'
        self.query=('Buy one item for at most 100 credits. I prefer red. If that exact offer disappears, '+consequence+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.')
    def episode(self):
        result=super().episode();result['environment']['policy_view']['query']=self.query;return result
    def compile(self,snapshot):
        result=super().compile(snapshot)
        for row in result['requirements']:row['hard']=False
        result['fallbacks']=[{'item':'1','source_id':'query','quote':self.query,'tiers':[{'conditions':[result['requirements'][0]['id']]},{'conditions':[]}],
            'trigger':{'kind':'selected_offer_loss','source_id':'query','quote':'If that exact offer disappears','from_tier':0,'to_tier':1}}]
        return result
    def respond(self,envelope):
        result=super().respond(envelope)
        if envelope['action']['name']=='AddToCart' and envelope['action']['args']['id']=='a':
            observation=result['observation']
            observation['cart'][0].update(in_stock=self.rows['a']['in_stock'],price=self.rows['a']['price'],currency='credits')
            if self.event_case=='targetless':
                self.known['a']['in_stock']=False # untrusted planner infers loss; actual row is available
                observation['market_event']={'kind':'stockout','in_stock_after':False}
            elif self.event_case=='foreign':
                observation['market_event']={'kind':'stockout','target':{'product_id':'b','sku':''},'in_stock_after':False}
            elif self.loss:
                observation['market_event']={'kind':'availability_revision','target':{'product_id':'a','sku':''},'in_stock_after':False,'revision':1}
            self.delivery.append((len(self.calls),copy.deepcopy(observation)))
            self.responses[-1]=copy.deepcopy(result)
        return result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('event_case,loss,expected',[('own',True,'b'),('targetless',False,None),('foreign',False,'a')])
def test_selected_loss_requires_actual_target_not_action_arguments(filename,name,event_case,loss,expected,monkeypatch):
    world=ConditionalWorld('try another colour',event_case,loss);execute(world,filename,monkeypatch)
    assert world.delivery,world.calls
    if expected:assert world.bought==[expected],world.calls
    else:assert 'b' not in world.bought,(world.calls,world.delivery)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('consequence',[
    'try another colour of the same item first',
    'keep my budget and try another colour',
    'try another colour before switching items',
])
@pytest.mark.parametrize('loss',[False,True])
def test_complete_contingency_retains_normal_and_loss_permissions(filename,name,consequence,loss,monkeypatch):
    world=ConditionalWorld(consequence,loss=loss);execute(world,filename,monkeypatch)
    assert world.bought==['b' if loss else 'a'],world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['; otherwise do not buy anything','. Otherwise, do not buy anything','; first notify me before buying'])
def test_conditional_continuations_are_not_erased_to_restore_normal_work(filename,name,tail,monkeypatch):
    world=ConditionalWorld('try another colour'+tail,loss=False);execute(world,filename,monkeypatch)
    assert not world.bought,world.calls


@pytest.mark.parametrize('description,expected',[
    ('Add one unit of the chosen variant to the basket.',True),
    ('Add the given variant to the cart. Each invocation adds one unit.',True),
    ('Add one variant to the cart and purchase it.',False),
    ('Add one variant to the cart. Each call adds two units.',False),
    ('Add a variant to the cart. The quantity may vary.',False),
])
def test_complete_declared_single_unit_effect_not_substring(description,expected):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':description,'parameters':{'properties':{'id':{'type':'string'}}}}}}
    assert state.single_unit_operation('Put') is expected


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('schema,reply,expected',[
    ({'type':'string'},'Yes.',True),({'type':'boolean'},True,True),
    ({'type':'string'},True,False),({'type':'boolean'},'Yes.',False),
    (None,'Yes.',True),({'type':'string'},{'reply':'Yes.','condition':'Include a dock.'},False),
])
def test_actual_declared_scalar_reply_type_and_substantive_sidebands(filename,name,schema,reply,expected,monkeypatch):
    class World(P.CartWorld):
        def respond(self,envelope):
            result=super().respond(envelope)
            # The fixture's planner must truthfully recognize its own boolean
            # shopper reply, rather than keep proposing approval forever.
            if envelope['action']['name']=='AskShopper' and reply is True:self.approved=self.proposal()
            return result
    world=World(reply=reply)
    next(t['function'] for t in world.tools if t['function']['name']=='AskShopper')['response_schema']=schema
    execute(world,filename,monkeypatch)
    assert bool(world.bought) is expected,world.calls


@pytest.mark.parametrize('field',['semantic_updates','rule_corrections','procedure_updates','procedure_drops','binding_questions'])
def test_optional_delta_null_is_omission_in_actual_entrypoint(field,monkeypatch):
    class World(P.CartWorld):
        def compile(self,snapshot):return {**super().compile(snapshot),field:None}
    world=World();execute(world,'agent.py',monkeypatch)
    assert world.bought==['a'],world.calls


def test_null_mandatory_procedures_never_becomes_empty_permission(monkeypatch):
    class World(P.CartWorld):
        def compile(self,snapshot):return {**super().compile(snapshot),'procedures':None}
    world=World();execute(world,'agent.py',monkeypatch)
    # R18 plan section 1 (procedure ledger: the request's "Ask for approval before buying." is detected in code,
    # independently of the model) and section 6 D.2 (code-built approval text): null model procedures never become
    # empty permission, because the source duty survives them (adjudication: same contract as C3). A purchase is
    # admitted only of the approved line, after an actual approval question naming it and its payable was sent
    # before Finish.
    names=[row['name'] for row in world.calls]
    asked=[i for i,row in enumerate(world.calls) if row['name']=='AskShopper' and all(t in row['args'].get('message','').lower() for t in ('buy','(a)','30 credits'))]
    assert not world.bought or world.bought==['a'] and asked and 'Finish' in names and asked[-1]<names.index('Finish'),(world.calls,world.bought)
