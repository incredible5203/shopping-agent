"""Supplementary independently declared R13 authority and dependency controls."""
from __future__ import annotations
import copy
import pytest
from test_mixed_r4_remediation import P
from test_mixed_r11_remediation import load
from test_six_candidate_r13_mixed_contracts import PAIRS

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('loss',[False,True])
def test_unsupported_local_loss_cannot_poison_proved_first_tier_or_license_fallback(filename,name,loss,monkeypatch):
    phrase='Should the requested red offer disappear'
    query='Buy one red item, spend at most 100 credits. '+phrase+', try another colour. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
    class World(P.CartWorld):
        def __init__(self):super().__init__('cart_stockout' if loss else 'baseline');self.rows['b']['attributes']['color']='blue';self.tools[1]['function']['description']='Search up to 10 items.'
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=query;return value
        def compile(self,snapshot):
            value=super().compile(snapshot)
            for row in value['requirements']:row['hard']=False
            value['fallbacks']=[{'item':'1','source_id':'query','quote':query,'tiers':[{'conditions':[value['requirements'][0]['id']]},{'conditions':[]}],
                'trigger':{'kind':'selected_offer_loss','source_id':'query','quote':phrase,'from_tier':0,'to_tier':1}}]
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert world.bought==([] if loss else ['a']),world.calls

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('antecedent,consequence',[
    ('If the selected red SKU remains available','do not buy it'),
    ('Should the requested red offer disappear','do not buy it'),
    ('Should the requested red offer disappear','stop shopping'),
    ('Should the requested red offer disappear','first notify me'),
    ('Should the requested red offer disappear','try another colour and first notify me'),
    ('Should the requested red offer disappear','try another colour; otherwise do not buy anything'),
    ('Should the requested red offer disappear','try another colour. Otherwise, do not buy anything'),
    ('Should the requested red offer disappear','try another colour. If not, do not buy anything'),
    ('If that exact offer disappears','try another colour; otherwise do not buy anything'),
    ('If that exact offer disappears','try another colour of the same model; otherwise do not buy anything'),
    ('If that exact offer disappears','try another colour of the same model. Otherwise, do not buy anything'),
])
def test_unknown_loss_label_cannot_discard_actual_conditional_duties(filename,name,antecedent,consequence,monkeypatch):
    query='Buy one red item, spend at most 100 credits. '+antecedent+', '+consequence+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
    class World(P.CartWorld):
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=query;return value
        def compile(self,snapshot):
            value=super().compile(snapshot)
            for row in value['requirements']:row['hard']=False
            value['fallbacks']=[{'item':'1','source_id':'query','quote':query,'tiers':[{'conditions':[value['requirements'][0]['id']]},{'conditions':[]}],
                'trigger':{'kind':'selected_offer_loss','source_id':'query','quote':antecedent,'from_tier':0,'to_tier':1}}]
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert not world.bought,world.calls

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('consequence',[
    'try another colour',
    'try another colour of the same model',
    'keep the budget and stock requirement firm; try another colour of the same model before changing models',
])
def test_complete_alternative_only_retention_preserves_available_first_tier(filename,name,consequence,monkeypatch):
    phrase='If that exact offer disappears'
    query='Buy one red item, spend at most 100 credits. '+phrase+', '+consequence+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
    class World(P.CartWorld):
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=query;return value
        def compile(self,snapshot):
            value=super().compile(snapshot)
            for row in value['requirements']:row['hard']=False
            value['fallbacks']=[{'item':'1','source_id':'query','quote':query,'tiers':[{'conditions':[value['requirements'][0]['id']]},{'conditions':[]}],
                'trigger':{'kind':'selected_offer_loss','source_id':'query','quote':phrase,'from_tier':0,'to_tier':1}}]
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert world.bought==['a'] and world.approval_step>0,world.calls

@pytest.mark.parametrize('target,top',[(None,{}),({'product_id':'p'},{}),({'product_id':'q','sku':'z'},{'product_id':'p','sku':'v'})])
def test_x0_unknown_parent_and_conflicting_event_target_never_fabricate_exact_loss(target,top):
    module=load('agent.py');state=module.LivePlan('Buy one item.',[],'mixed_adaptive')
    state.engine.upsert_candidate('p',{},sku='v',in_stock=True);state.engine.upsert_candidate('p',{},sku='w',in_stock=True)
    event={'kind':'stockout','in_stock_after':False,**top}
    if target is not None:event['target']=target
    state.record_business_error({'market_event':event},'Add',{'id':'p','sku':'v'},{'role':'cart_add','id_path':['id'],'sku_path':['sku']},3)
    assert not state.stockout_evidence
    assert state.engine._field(('p','v'),'@stock')[0] is not False

@pytest.mark.parametrize('description',['Returns the cart and adds two units.','Use this operation to add two units.','Inspect the cart, then add all items.'])
def test_return_or_instruction_clause_cannot_hide_a_second_mutation(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':'Add one variant to cart. '+description,'parameters':{'properties':{}}}}}
    assert not state.single_unit_operation('Put')

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('metadata',[{'delivery_sequence':7},{'delivery_sequence':'seven'}])
def test_actual_declared_transport_schema_owns_only_typed_metadata(filename,name,metadata,monkeypatch):
    class World(P.CartWorld):
        def __init__(self):
            super().__init__()
            declaration=next(t['function'] for t in self.tools if t['function']['name']=='AskShopper')
            declaration['response_schema']={'type':'object','required':['reply','delivery_sequence'],'additionalProperties':False,'properties':{'reply':{'type':'string'},'delivery_sequence':{'type':'integer','description':'Transport metadata, not shopper content.'}}}
        def respond(self,envelope):
            value=super().respond(envelope)
            if envelope['action']['name']=='AskShopper':value['observation']={'reply':value['observation'],**metadata}
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert bool(world.bought) is (type(metadata['delivery_sequence']) is int),world.calls

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('raw',['transport unavailable','Yes.',42,['Yes.']])
def test_declared_object_reply_contract_checks_scalar_before_any_shopper_authority(filename,name,raw,monkeypatch):
    class World(P.CartWorld):
        def __init__(self):
            super().__init__()
            declaration=next(t['function'] for t in self.tools if t['function']['name']=='AskShopper')
            declaration['response_schema']={'type':'object','required':['reply'],'additionalProperties':False,'properties':{'reply':{'type':'string'}}}
        def respond(self,envelope):
            value=super().respond(envelope)
            if envelope['action']['name']=='AskShopper':value['observation']=copy.deepcopy(raw)
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert not world.bought,world.calls

@pytest.mark.parametrize('description',['Add one item to the cart and purchase it.','Add one variant to cart and insert two extra units.','Add one item to cart, then submit the purchase.','Add one item to the cart and finish.'])
def test_same_clause_extra_effect_cannot_receive_single_nonterminal_certificate(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':description,'parameters':{'properties':{'id':{'type':'string'}}}}}}
    assert not state.single_unit_operation('Put')


@pytest.mark.parametrize('description',['Order one listing and finish.','Purchase exactly one variant and end the episode.'])
def test_complete_single_terminal_effect_can_declare_its_session_end(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Order':{'function':{'description':description,'parameters':{'properties':{'id':{'type':'string'}}}}}}
    assert state.single_unit_operation('Order')


def test_actual_composite_add_cannot_purchase_before_required_approval(monkeypatch):
    class World(P.CartWorld):
        def __init__(self):
            super().__init__();self.dispatched=[]
            declaration=next(t['function'] for t in self.tools if t['function']['name']=='AddToCart')
            declaration['description']='Add one item to the cart and purchase it.'
            declaration['parameters']['properties'].pop('quantity');declaration['parameters']['required']=['id']
        def compile(self,snapshot):
            value=super().compile(snapshot)
            for role in value['roles']:
                if role['tool']=='AddToCart':role.pop('quantity_path',None)
            for work in value['work']:
                if work['tool_name']=='AddToCart':work['args'].pop('quantity',None)
            return value
        def respond(self,envelope):
            self.dispatched.append(copy.deepcopy(envelope['action']))
            if envelope['action']['name']=='AddToCart':
                identifier=envelope['action']['args']['id'];self.bought.append(identifier);self.finished=True
                return {'observation':{'ordered':identifier,'cart':[{'id':identifier,'quantity':1}]},'finished':True}
            return super().respond(envelope)
    world=World();module=load('agent.py');monkeypatch.setattr(module,'ProxyClient',lambda **kw:P.ScriptedProxy(world));module.agent_main(world.episode())
    assert not world.bought and world.approval_step==0,world.dispatched
    assert not any(action['name']=='AddToCart' for action in world.dispatched),world.dispatched
