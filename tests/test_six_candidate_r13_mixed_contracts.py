"""Independent R13 acceptance contracts authored before implementation.

Scripted native entrypoints and adverse resource contracts, not race scores.
Published review probes are not imported by this file.
"""
from __future__ import annotations
import ast
import copy
import hashlib
from pathlib import Path
import subprocess
import pytest
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r11_remediation import load
from test_mixed_specialization_common import money_episode

PAIRS=[('agent.py','X0'),('alternate.py','X1')]

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price,expected',[
    ('between 28 and 34 credits',33,True),('from 28 credits to 34 credits',34,True),
    ('28 to 34 credits',27,False),('between 34 and 28 credits',30,False),
    ('between 28 and 34 TOKENS',30,False),('between 28 and 34 credits; include a stand',30,False),
    ('Anything up to 34 credits.',33,True),('up to 34 credits is fine',35,False),
    ('My budget is at most 34 credits.',33,True),
])
def test_source_bound_complete_relation(filename,name,answer,price,expected,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=price,phrase='around 30 credits',cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    if expected:assert len(questions)==2 and questions[-1][0].startswith('May I buy')

@pytest.mark.parametrize('filename,name',PAIRS)
def test_duplicate_staging_is_one_operand_not_two_questions(filename,name,monkeypatch):
    phrase='Wanted red item around 30 credits'
    world,questions,state=money_episode(filename,name,monkeypatch,'At most 30 credits.',price=29,phrase=phrase,metadata_quote=phrase,cap=30)
    assert world.bought==['a'],(world.calls,questions)
    assert len(questions)==2 and questions[0][0].count('Clarify spending relation')==1
    assert questions[-1][0].startswith('May I buy')
    debts=state.money_uncertainties if name=='X0' else state.financial_unknown
    assert len(debts)==1

@pytest.mark.parametrize('case',['foreign_nested','preferred_unopened','own_loss'])
def test_native_x0_fallback_keeps_actual_event_and_visible_rival(case,monkeypatch):
    query='Buy one red item, spend at most 100 credits. If that exact offer disappears, try another colour. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
    class World(P.CartWorld):
        def __init__(self):
            super().__init__('cart_stockout' if case!='foreign_nested' else 'baseline')
            self.rows['b']['attributes']['color']='blue'
            if case in {'foreign_nested','preferred_unopened'}:self.rows['c']=dict(copy.deepcopy(self.rows['a']),id='c',price=42)
            if case=='foreign_nested':self.rows['c']['attributes']['color']='blue'
            self.tools[1]['function']['description']='Search the catalog. Returns up to 12 items.'
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=query;return value
        def compile(self,snapshot):
            value=super().compile(snapshot)
            for row in value['requirements']:row['hard']=False
            value['fallbacks']=[{'item':'1','source_id':'query','quote':query,'tiers':[{'conditions':[value['requirements'][0]['id']]},{'conditions':[]}],
                'trigger':{'kind':'selected_offer_loss','source_id':'query','quote':'If that exact offer disappears','from_tier':0,'to_tier':1}}]
            return value
        def choose(self):
            if case=='preferred_unopened':self.reads['c']=1
            return super().choose()
        def respond(self,envelope):
            value=super().respond(envelope)
            if case=='foreign_nested' and envelope['action']['name']=='AddToCart' and envelope['action']['args']['id']=='a':
                self.known['a']['in_stock']=False # imperfect planner proposes blue; runtime actual red remains true
                self.rows['c']['in_stock']=False
                value['observation']['market_event']={'kind':'stockout','target':{'product_id':'c','sku':''},'in_stock_after':False}
            return value
    world=World();module=load('agent.py');monkeypatch.setattr(module,'ProxyClient',lambda **kw:P.ScriptedProxy(world));module.agent_main(world.episode())
    if case=='own_loss':assert world.bought==['b'],world.calls
    else:assert 'b' not in world.bought,(world.calls,world.bought)
    if case=='foreign_nested':assert world.rows['a']['in_stock']==5

@pytest.mark.parametrize('description',[
    'Add a specific variant to the basket; quantity defaults to 1.',
    'Add a variant to the cart (one unit per call).',
    'Add a specific variant to the cart. Use inspect_cart to verify.',
    'Add a selected item to the basket. The order is placed separately.',
    'Add a variant to the cart. Returns all items currently in the cart.',
])
def test_single_effect_cardinality_separate_from_explanatory_clauses(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':description,'parameters':{'properties':{'id':{'type':'string'}}}}}}
    assert state.single_unit_operation('Put')

@pytest.mark.parametrize('description',[
    'Add a variant to the cart; quantity defaults to 2.',
    'Add a variant to cart, except two items are added on weekends.',
    'Add all products to the cart.', 'Add a variant to the cart unless quantity changes.',
])
def test_unknown_or_batch_effect_never_receives_one_unit_certificate(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan)
    state.tools={'Put':{'function':{'description':description,'parameters':{'properties':{}}}}}
    assert not state.single_unit_operation('Put')

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('reply,expected',[('No — matte please.',True),('No, it has to be matte.',True),('No, keep matte.',True),('No. I want matte.',True),('Nope, I need matte.',True),('No, keep matte. Include a stand.',False)])
def test_scoped_refusal_retains_unique_value_and_fresh_consent(filename,name,reply,expected,monkeypatch):
    from test_mixed_r12_remediation import test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules
    test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules(filename,name,reply,expected,monkeypatch)

@pytest.mark.parametrize('field',['requirement_updates','unit_relations','cost_quotes','effect_reconciliations','drops','changes','completed_procedures','procedure_actions','binding_corrections','rule_updates','transactions','pending_revisions','value_resolutions'])
def test_optional_null_delta_is_omission_not_completed_proof(field):
    module=load('agent.py');state=module.LivePlan('Buy one item.',[],'mixed_adaptive');state.request_compiled=True
    cleaned,_=state.clean_advisory({field:None})
    assert field not in cleaned
    assert not state.engine.completed

@pytest.mark.parametrize('filename,name',PAIRS)
def test_frozen_model_policy_and_native_scheduler_asts(filename,name):
    old=subprocess.check_output(['git','show','598ed46:implementations/mixed_adaptive/'+filename],cwd=Path(__file__).resolve().parents[1]).decode()
    current=target(filename).read_text()
    names=['InferenceModelPolicy']+(['schedule_observed_question'] if name=='X0' else ['choose_action','progress'])
    for key in names:
        def find(text):return [ast.dump(node,include_attributes=False) for node in ast.walk(ast.parse(text)) if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name==key]
        # R18 plan section 5: only InferenceModelPolicy of a source authorised in model-policy-deltas.json may change
        # (checkpoint.py reports it); the native scheduler methods stay exactly preserved.
        authorised=key=='InferenceModelPolicy' and 'implementations/mixed_adaptive/'+filename in __import__('json').loads((Path(__file__).resolve().parents[1]/'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']
        # R19 plan decision D2 (user, December 8, 2026): X0's protected question scheduler is opened; another engine's
        # native method changes only through its own mechanism when a measurement shows the need. Either change is
        # accepted only as the exact current AST recorded in the R19 native-method-deltas.json.
        deltas=Path(__file__).resolve().parents[1]/'notes/six-candidate-r19-remediation/native-method-deltas.json'
        recorded={row['after_ast_sha256'] for row in (__import__('json').loads(deltas.read_text())['deltas'] if deltas.is_file() else [])
                  if row['source']=='implementations/mixed_adaptive/'+filename and row['method'].rsplit('.',1)[-1]==key}
        authorised=authorised or bool(find(current)) and all(hashlib.sha256(dump.encode()).hexdigest() in recorded for dump in find(current))
        assert find(old) and find(current) and (authorised or find(old)==find(current)),key
    assert len(current.encode())<900000
