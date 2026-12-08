"""R12 native SINGLE monetary, capability, reserve and receipt controls.

Adapters describe actual source records; the controllers choose every action.
Git4ff is a read-only exact previous delivery, never an archived winner.
"""
import ast
import copy
import hashlib
import importlib.util
import json
from os import getenv
from pathlib import Path
import subprocess
import sys

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product
from test_single_r10_remediation import money_case
from test_single_partial_money_direction import episode as partial_money
from test_single_r3_remediation import run_recorded_tf6
from test_single_r5_remediation import interpreted
from test_single_specialization_common import uncertain_contract
from r3_tf6_world import RecordedTF6World

ROOT = Path(__file__).resolve().parents[1]
CONTROL = '4ff492d'
HASHES = {'agent.py': '8e612a51408aa9ab3ba432ed4fce995edd4fb4163cde18e7083779f09f222ef7',
          'alternate.py': 'b478e004f85a065f8191f1c3eb27ba3dc912503420d34aa36a869bb4e2c044f2'}


@pytest.fixture
def s0(monkeypatch):
    path=ROOT/('miners/01_single_precision/agent.py' if getenv('ORO_PARITY_ARTIFACTS')=='1' else 'implementations/single_precision/agent.py')
    spec=importlib.util.spec_from_file_location('r12_only_s0',path)
    module=importlib.util.module_from_spec(spec);monkeypatch.setitem(sys.modules,spec.name,module);spec.loader.exec_module(module)
    return module


def previous(candidate, tmp_path):
    filename = 'agent.py' if hasattr(candidate, 'VerificationFSM') else 'alternate.py'
    value = subprocess.check_output(['git', 'show', CONTROL+':implementations/single_precision/'+filename], cwd=ROOT)
    assert hashlib.sha256(value).hexdigest() == HASHES[filename]
    path = tmp_path/filename
    path.write_bytes(value)
    spec = importlib.util.spec_from_file_location('r12_control_'+filename.replace('.', '_'), path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class BindingPatch:
    """Change evidence declarations in the shared truthful TF6 adapter only."""
    def __init__(self, monkeypatch, transform):
        self.mp, self.transform = monkeypatch, transform
    def setattr(self, target, name, factory):
        assert name == 'ProxyClient'
        proxy = factory()
        ordinary = proxy.output
        def output(payload):
            value = ordinary(payload)
            context = json.loads(payload['messages'][-1]['content'])
            return self.transform(value, context)
        proxy.output = output
        self.mp.setattr(target, name, lambda **kw: proxy)


def native_tf6(candidate, monkeypatch, *, mode='normal', transform=lambda value, context: value,
               topk=False, limit=30, products=None, description=None, role='buy'):
    world = RecordedTF6World(mode)
    if products is not None: world.products = copy.deepcopy(products)
    if description:
        name = {'buy':'place_test_order','cart_add':'add_to_cart','stock':'inspect_stock','cart_view':'inspect_cart'}[role]
        next(t for t in world.tools if t['function']['name'] == name)['function']['description'] = description
    original_episode, original_handle = world.episode, world.handle
    def episode():
        result = original_episode()
        result['environment']['policy_view']['max_steps'] = limit
        return result
    def handle(name, args):
        result = original_handle(name, args)
        if topk and name in {'search', 'filter'}:
            result.pop('total', None); result.pop('complete', None)
        return result
    world.episode, world.handle, world.max_steps = episode, handle, limit
    client, events = run_recorded_tf6(candidate, BindingPatch(monkeypatch, transform), world)
    return world, client, events


@pytest.mark.parametrize('source', ['A 100 credits upper limit', 'My max is 100 credits', 'A top price of 100 credits', 'Our total spending limit is 100 credits', 'An upper spending bound of 100 credits', '100 credits being our hard spending limit', 'The maximum total price equals 100 credits'])
@pytest.mark.parametrize('answer', ['At most 100 credits.', 'At most 100 credits, thanks!', 'I can spend up to 100 credits.', 'My limit is 100 credits.', '100 credits is the maximum.'])
def test_source_registered_financial_readback_has_native_natural_scope(candidate, monkeypatch, source, answer):
    world, _, events = money_case(candidate, monkeypatch, source=source, response=answer)
    money = [c for c in world.calls if c['name']=='AskShopper' and 'Budget meaning only.' in c['args']['message']]
    assert world.purchases and world.reply_count == 1+len(money), (world.calls, events)
    assert 'May I buy' in [c['args']['message'] for c in world.calls if c['name']=='AskShopper'][-1]


@pytest.mark.parametrize('answer', ['At most 100 tokens.', 'At most 101 credits.', 'At most 100 credits. Include a cable.', 'At most 100 credits, plus delivery tomorrow.', 'Yes.'])
def test_known_cap_never_uses_wrong_value_unit_extra_duty_or_assent(candidate, monkeypatch, answer):
    world, _, events = money_case(candidate, monkeypatch, source='A 100 credits upper limit', response=answer)
    assert not world.purchases, (world.calls, events)


@pytest.mark.parametrize('amount,price,allowed', [(120,110,True),(80,81,False),(80,80,True)])
def test_genuinely_approximate_target_can_receive_a_different_precise_amount(candidate, monkeypatch, amount, price, allowed):
    world, _, events = money_case(candidate, monkeypatch, source='My budget is around 100 credits', response=f'At most {amount} credits.', price=price)
    assert bool(world.purchases) is allowed, (world.calls, events)
    if allowed: assert world.reply_count == 2


@pytest.mark.parametrize('price', [19,20,110])
def test_precise_answer_to_approximation_preserves_independent_hard_cap(candidate, monkeypatch, price):
    world, events = partial_money(candidate, monkeypatch, 'My budget is around 30 credits', 'At most 120 credits.', price, extra='The total must stay below 20 credits')
    assert bool(world.purchases) is (price<20), (world.calls, events)


@pytest.mark.parametrize('price', [24,25,34,35,36])
def test_approximate_target_can_receive_a_complete_precise_interval(candidate, monkeypatch, price):
    world,events=partial_money(candidate,monkeypatch,'My budget is around 30 credits','At least 25 credits and at most 35 credits.',price)
    assert bool(world.purchases) is (25<=price<=35),(world.calls,events)


@pytest.mark.parametrize('source', ['My budget is not around 30 credits','My budget is florbidly 30 credits','My budget is around 30 credits with an unparsed obligation'])
def test_approximate_center_cannot_own_unknown_source_residuals(candidate, monkeypatch, source):
    world,events=partial_money(candidate,monkeypatch,source,'At most 40 credits.',35)
    assert not world.purchases,(world.calls,events)


@pytest.mark.parametrize('answer,allowed', [('At most 120 credits.',False),('At most 120 credits, thanks!',False),('My limit is 120 credits.',False),('At most 121 credits.',False),('At most 120 tokens.',False),('No. At most 120 credits.',False),('Yes, at most 120 credits.',True),('Yes. At most 120 credits.',True),('Please buy it. At most 120 credits.',True),('Yes. At most 120 credits. Include a cable.',False)])
def test_financial_readback_has_no_purchase_authority_without_independent_source_act(candidate,monkeypatch,answer,allowed):
    source='My budget is around 100 credits'
    world=World(products=[product(price=110)],approval=True)
    world.query=f'Buy one red widget. {source}. Ask for approval before buying. Use at most four questions.'
    world.shopper=lambda message:'At most 120 credits.'if 'Budget meaning only.'in message else answer
    _,events=run(candidate,monkeypatch,world,lambda value:uncertain_contract(value,source))
    assert bool(world.purchases)is allowed,(world.calls,events)
    assert any('May I buy'in call['args'].get('message','')for call in world.calls)
    assert world.reply_count<=4


def test_financial_source_role_guard_preserves_actual_refusal_and_fresh_alternative_permission(candidate,monkeypatch):
    source='My budget is around 100 credits'
    world=World(products=[product('a',price=110),product('b',price=100)],approval=True)
    world.query=f'Buy one red widget. {source}. Ask for approval before buying. Use at most four questions.'
    def shopper(message):
        if 'Budget meaning only.'in message:return 'At most 120 credits.'
        return 'No. At most 120 credits.'if world.reply_count==1 else 'Yes.'
    world.shopper=shopper
    _,events=run(candidate,monkeypatch,world,lambda value:uncertain_contract(value,source))
    assert world.purchases and chosen(world)['id']=='b',(world.calls,events)
    assert world.reply_count==3


@pytest.mark.parametrize('empty_paths', [None, []])
def test_argument_free_path_representation_recovers_without_weakening_required_slots(candidate, monkeypatch, empty_paths):
    def transform(value, context):
        if 'query' in context:
            next(d for d in value['tools'] if d['role']=='cart_view')['paths'] = empty_paths
        return value
    world, _, events = native_tf6(candidate, monkeypatch, transform=transform)
    assert world.orders, (world.calls, events)


@pytest.mark.parametrize('suffix', [' Each call adds 2 units.', ' (Each call adds ten units.)', '; quantity is not fixed.', '. Adds every available unit.', '. Quantity is 2.', '. Quantity equals 2.', '. Quantity: 2.', '. Quantity = 2.', '. Quantity defaults to 2.', '. Quantity added is 2.', '. Batch size is 2.', '. 2 units per call.', '. Units per call: 2.', '. Quantity is 1.5.'])
def test_complete_insertion_declaration_cannot_hide_multiplicity(candidate, monkeypatch, suffix):
    world, _, events = native_tf6(candidate, monkeypatch, description='Add a variant to the cart'+suffix, role='cart_add')
    assert not world.orders and not any(c['name']=='add_to_cart' for c in world.calls), (world.calls, events)


@pytest.mark.parametrize('suffix', ['. Quantity is 1.', '. Quantity: one.', '. Quantity equals 1.0.', '. Batch size is 1.', '. Stock quantity is 2; dimensions are 2 by 4.', '. Inventory quantity is 3. Multiple calls add more units.'])
def test_quantity_owner_keeps_single_insertions_and_unrelated_stock_facts(candidate, monkeypatch, suffix):
    world, _, events = native_tf6(candidate, monkeypatch, description='Add a variant to the cart'+suffix, role='cart_add')
    assert world.orders, (world.calls, events)


@pytest.mark.parametrize('message_limit', [240, 1000])
def test_meaning_question_names_actual_delivered_property_scope_and_fits_schema(candidate, monkeypatch, message_limit):
    rows=[product('a',price=30),product('b',price=40)]
    for row,grade in zip(rows,['basic','premium']):row['attributes']['grade']=grade
    world=World(products=rows,approval=True,constraints=[],message_limit=message_limit)
    world.query+=' Ask about grade.'
    text='It must be premium. Our previous unit faltered repeatedly.'
    world.shopper=lambda message:text if message.startswith('For your request') and 'observed property grade' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value=interpreted(context,changes=[{'action':'add','target':'new:1:grade','field':'grade','op':'eq','value':'premium','unit':'','hard':True,'quote':'It must be premium'}])
            return value
    def mutate(value):
        value['rules']['questions_limit']=3
        value['clarifications']=[{'item':'1','field':'grade','hint_quote':'grade'}]
    _,events=run(candidate,monkeypatch,world,mutate,Proxy,limit=38)
    messages=[c['args']['message']for c in world.calls if c['name']=='AskShopper']
    assert all(len(message)<=message_limit for message in messages)
    meaning=[message for message in messages if message.startswith('Meaning check only:')]
    if message_limit==1000:
        assert world.purchases and len(meaning)==1,(world.calls,events)
        assert 'Our previous unit faltered repeatedly' in meaning[0]
        assert messages[0] in meaning[0] and 'observed property grade' in meaning[0]
        assert world.reply_count==3 and messages[-1].startswith('May I buy')
    else:
        assert not meaning and not world.purchases,(world.calls,events)


@pytest.mark.parametrize('description', ['Checkout the cart. Ends the session.', 'Complete the purchase of the cart contents. Ends the session.', 'Submit the order for everything in the basket.'])
def test_actual_whole_cart_purchase_scope_is_preserved(candidate, monkeypatch, description):
    world, _, events = native_tf6(candidate, monkeypatch, description=description)
    assert world.orders, (world.calls, events)


@pytest.mark.parametrize('description', ['Check final price and current stock for the exact variant.', 'Return total price and availability for this SKU.', 'Get a quote of stock and price for this variant.'])
def test_variant_stock_refresh_does_not_become_a_basket_quote_loop(candidate,monkeypatch,description):
    def transform(value,context):
        if 'query' in context:value['tools'].append({'name':'inspect_stock','role':'quote','args':{},'paths':{'id':['product_id'],'sku':['sku']}})
        return value
    world,client,events=native_tf6(candidate,monkeypatch,description=description,role='stock',transform=transform)
    assert world.orders and len(world.calls)<=12,(world.calls,events)
    assert sum(c['name']=='inspect_stock'for c in world.calls)<=2


@pytest.mark.parametrize('description', ['Show the items currently in your cart.', 'Return the contents of the cart.', 'Inspect the cart.'])
def test_s0_current_cart_identity_does_not_require_one_read_verb(s0,monkeypatch,description):
    def transform(value,context):
        if context.get('tool',{}).get('name')=='inspect_cart' and context.get('observation',{}).get('cart')==[]:
            value.pop('cost',None)
            value['cart_identity']={'lines_path':['cart'],'quote':description}
        return value
    world,client,events=native_tf6(s0,monkeypatch,description=description,role='cart_view',transform=transform)
    assert world.orders,(world.calls,events)


@pytest.mark.parametrize('route', ['post', 'post_verbose'])
@pytest.mark.parametrize('message', [None, ['bad-node'], {'content': '```json\n{bad json\n```'}])
def test_malformed_receipt_reaches_cost_and_non_thinking_quarantine(candidate, monkeypatch, route, message):
    monkeypatch.setenv('ORO_MINER_MODEL_PIN', candidate.InferenceModelPolicy.LIGHT)
    world = World()
    def reject(n, payload):
        return {'model':payload['model'],'usage':{'cost':0.125,'reasoning_tokens':1},
                'choices':[{'finish_reason':'stop','message':message}]}
    client = TraceProxy('single_precision', world, reject=reject, verbose=route=='post_verbose')
    monkeypatch.setattr(candidate, 'ProxyClient', lambda **kw:client)
    events=[]; candidate.run_episode(world.episode(), telemetry=events)
    assert not world.calls and len(client.requests)==1
    receipt=next(e for e in events if e.get('event')=='inference')
    assert receipt['outcome']=='thinking_contract_violated'
    assert receipt['cost_usd']=='0.125' and receipt['reported_cost']=='0.125'


@pytest.mark.parametrize('choices',[None,[],['invalid-first-choice'],[{}]])
@pytest.mark.parametrize('reasoning',[0,1])
def test_missing_choices_cannot_skip_receipt_validation_or_execute_a_fabricated_answer(candidate,monkeypatch,choices,reasoning):
    monkeypatch.setenv('ORO_MINER_MODEL_PIN',candidate.InferenceModelPolicy.LIGHT)
    world=World()
    def reject(n,payload):
        if n>1:return NotImplemented
        return {'model':payload['model'],'usage':{'cost':0.125,'reasoning_tokens':reasoning},'choices':choices}
    client=TraceProxy('single_precision',world,reject=reject)
    monkeypatch.setattr(candidate,'ProxyClient',lambda **kw:client)
    events=[];candidate.run_episode(world.episode(),telemetry=events)
    receipt=next(e for e in events if e.get('event')=='inference')
    assert receipt['cost_usd']=='0.125'and receipt['reported_cost']=='0.125'
    if reasoning:
        assert receipt['outcome']=='thinking_contract_violated'and len(client.requests)==1 and not world.calls
    else:
        assert world.purchases and len(client.requests)>1
        assert all(e.get('reported_cost')=='0.125'for e in events if e.get('event')=='inference')


def test_model_policy_ast_remains_exactly_the_previous_delivery(candidate, tmp_path):
    control=previous(candidate,tmp_path)
    def policy(module):
        return ast.dump(next(n for n in ast.parse(Path(module.__file__).read_text()).body if isinstance(n,ast.ClassDef)and n.name=='InferenceModelPolicy'),include_attributes=False)
    # R18 plan section 5 (user decision; notes/six-candidate-r18-remediation/model-policy-deltas.json): the InferenceModelPolicy AST may change
    # only for an authorised source, and checkpoint.py reports every such change. Any other source stays pinned.
    source='implementations/single_precision/'+('agent.py' if hasattr(candidate,'VerificationFSM') else 'alternate.py')
    authorised=json.loads((ROOT/'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']
    assert policy(control)==policy(candidate) or source in authorised


@pytest.mark.parametrize('tail',['; at most 10 TOKENS',';at most 10TOKENS','; Total under 10 TOKENS',';Total under 10TOKENS',';My budget is at most 10TOKENS','; Total must stay below 10scrip','; no less than 10TOKENS','; equal to 10TOKENS',';at most 10creditsExtra'])
@pytest.mark.parametrize('base',['Buy one red widget under 30 credits','Buy one red widget. Budget 30 credits'])
def test_complete_source_inventory_retains_spaced_and_compact_unowned_financial_siblings(candidate,monkeypatch,tail,base):
    world=World(products=[product(price=20)],budget=30)
    world.query=base+tail+'.'
    _,events=run(candidate,monkeypatch,world)
    assert not world.purchases and not world.calls,(world.calls,events)


@pytest.mark.parametrize('spacing',['',' '])
@pytest.mark.parametrize('operator,strict',[('at most',False),('under',True)])
@pytest.mark.parametrize('price',[9,10,11])
def test_compact_declared_unit_preserves_actual_tighter_relation_boundary(candidate,monkeypatch,spacing,operator,strict,price):
    world=World(products=[product(price=price)],budget=30)
    world.query=f'Buy one red widget under 30 credits; {operator} 10{spacing}credits.'
    _,events=run(candidate,monkeypatch,world,lambda value:value['rules'].update(budget=10,budget_strict=strict))
    assert bool(world.purchases)is(price<10 if strict else price<=10),(world.calls,events)


@pytest.mark.parametrize('field,unit',[('weight','kg'),('capacity','GB'),('power_budget','watts')])
@pytest.mark.parametrize('spacing',['',' '])
def test_compact_property_unit_has_source_owned_nonfinancial_scope(candidate,monkeypatch,field,unit,spacing):
    quote=f'total {field.replace("_"," ")} under 40{spacing}{unit}'
    condition={'id':'measurement','field':field,'op':'lt','value':40,'unit':unit,'hard':True,'quote':quote}
    world=World(products=[product(attributes={'color':'red',field:{'value':30,'unit':unit}})],constraints=[condition])
    world.query='Buy one widget within 100 credits. Require '+quote+'. Use at most four questions.'
    _,events=run(candidate,monkeypatch,world)
    assert world.purchases,(world.calls,events)


@pytest.mark.parametrize('owner',['model','item_count','question_count','step_count'])
def test_compact_numbers_keep_bound_identifier_item_and_agent_resource_owners(candidate,monkeypatch,owner):
    world=World(products=[product(price=20)],budget=30)
    world.query='Buy one red widget under 30 credits.'
    def mutate(value):
        if owner=='question_count':value['rules']['questions_limit']=3
    if owner=='model':
        world.products[0]['attributes']['model']='X10TOKENS'
        quote='model X10TOKENS'
        world.query+=' Require '+quote+'.'
        world.constraints.append({'id':'model','field':'model','op':'eq','value':'X10TOKENS','unit':'','hard':True,'exact':True,'quote':quote})
    elif owner=='item_count':world.query+=' Buy a total of 1widget.'
    elif owner=='question_count':world.query+=' Total of 3questions from your side, no more.'
    else:world.query+=' You have a total of 28steps.'
    _,events=run(candidate,monkeypatch,world,mutate)
    assert world.purchases,(world.calls,events)


@pytest.mark.parametrize('renamed', [False, True])
def test_native_search_rank_survives_id_permutation_with_actual_finish_reserve(candidate, monkeypatch, tmp_path, renamed):
    template = RecordedTF6World().products
    rows=[]
    for index in range(10):
        value=copy.deepcopy(template[min(index,2)])
        value['product_id']=('q'+str(index) if renamed else ('z99' if index==0 else 'a'+str(index)))
        value['variants'][0]['sku']=value['product_id']+'-sku'
        rows.append(value)
    world, client, events=native_tf6(candidate, monkeypatch, products=rows, limit=10)
    assert world.orders and world.orders[-1]['product_id']==rows[0]['product_id'], (world.calls, events)
    views=[c['args']['product_id'] for c in world.calls if c['name']=='view']
    assert views[0]==rows[0]['product_id']
    if hasattr(candidate,'PrecisionProofs') and not renamed:
        old=previous(candidate,tmp_path)
        control, old_client, old_events=native_tf6(old, monkeypatch, products=rows, limit=10)
        assert not control.orders
        assert len(world.calls)<=10 and len(client.requests)<len(old_client.requests)


def test_s1_uses_returned_list_positions_instead_of_extractor_record_order(candidate,monkeypatch):
    def transform(value,context):
        if context.get('tool',{}).get('name')=='search':value['records'].reverse()
        return value
    world,client,events=native_tf6(candidate,monkeypatch,transform=transform)
    assert world.orders,(world.calls,events)
    if hasattr(candidate,'PrecisionProofs'):
        assert next(c['args']['product_id']for c in world.calls if c['name']=='view')=='h1'


@pytest.mark.parametrize('scope', ['selected','global','visible_preferred','stale','wrong_target','global_cheapest','wrong_next_tier','negative_transition'])
def test_selected_offer_contingency_cannot_become_global_tier_exhaustion(candidate, monkeypatch, scope):
    def transform(value, context):
        if 'query' in context:
            source=context['query'][context['query'].index('If '):]
            value['fallbacks'][0]['trigger']={'kind':'selected_offer_loss','quote':source,'next_tier':2 if scope=='wrong_next_tier' else 1}
            if scope=='global_cheapest':
                value['objective']={'mode':'lexicographic','scope':'item','criteria':[{'field':'@price','direction':'min'}],'global':True,'quote':'cheapest'}
        return value
    world=RecordedTF6World('stockout')
    if scope=='global':
        world.query=world.query.replace('If that exact color/model disappears', 'If every eligible preferred offer disappears')
    if scope=='negative_transition':
        world.query=world.query.replace('try another color', 'do not try another color')
    if scope=='global_cheapest': world.query+=' Choose the cheapest eligible item.'
    if scope=='visible_preferred':
        other=copy.deepcopy(world.products[0]);other['product_id']='other';other['variants'][0]['sku']='other-red'
        world.products.append(other)
    ordinary=world.handle
    def handle(name,args):
        if scope in {'stale','wrong_target'} and name=='add_to_cart':
            mode=world.mode;world.mode='normal';out=ordinary(name,args);world.mode=mode
            out['market_event']={'kind':'stockout','target':{'product_id':args['product_id'] if scope=='stale' else 'another', 'sku':args['sku'] if scope=='stale' else 'another-sku'},'in_stock_after':False}
            return out
        out=ordinary(name,args)
        if name in {'search','filter'}:
            out.pop('total',None);out.pop('complete',None)
        return out
    world.handle=handle
    client,events=run_recorded_tf6(candidate,BindingPatch(monkeypatch,transform),world)
    if scope=='selected':
        assert world.orders and world.orders[-1]['sku']=='h2-b', (world.calls,events)
    elif scope in {'global','global_cheapest','wrong_next_tier','negative_transition'}:
        assert not world.orders, (world.calls,events)
    elif world.orders:
        assert world.orders[-1]['sku'] in {'h1-r','other-red'}


def test_complete_catalog_over_budget_preferred_offer_does_not_block_affordable_fallback(candidate, monkeypatch):
    world=RecordedTF6World()
    ordinary=world.handle
    def handle(name,args):
        if name=='add_to_cart' and args.get('sku')=='h1-r':
            world.variant('h1','h1-r')[1]['price']=499
        return ordinary(name,args)
    world.handle=handle
    client,events=run_recorded_tf6(candidate,monkeypatch,world)
    assert world.orders and world.orders[-1]['sku']=='h2-b', (world.calls,events)


@pytest.mark.parametrize('sideband', ['ordinary','shopper_change','store_event','conversion','unknown_condition','fake_binding','selected','reference','objective'])
def test_observation_debt_needs_bounded_record_and_fresh_independent_proof(candidate, monkeypatch, sideband):
    rows=[product('a',price=30),product('b',price=40),product('c',price=50)]
    if sideband=='shopper_change': rows[2]['shopper_statement']='It needs delivery tomorrow.'
    if sideband=='store_event': rows[2]['market_notice']={'kind':'store','old_policy':'delivery not required','current_policy':'ask shopper about delivery'}
    if sideband=='conversion': rows[2]['unit_transform']={'from':'credits','to':'tokens','factor':2}
    if sideband in {'unknown_condition','fake_binding'}: rows[2]['unowned_notice']='A warranty is required.'
    world=World(products=rows,approval=True,optimize=sideband=='objective')
    if sideband=='shopper_change':
        statement='shopper_statement is a fresh statement from the actual shopper.'
        world.tools[1]['function']['description']+=' '+statement
    if sideband=='reference':
        world.query+=' It needs the same capacity as c.'
        world.constraints.append({'id':'ref','field':'capacity','op':'eq','value':12,'unit':'','hard':True,'exact':True,'quote':'same capacity as c','reference':{'id':'c','field':'capacity'}})
    world.shopper=lambda message:'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Failed(TraceProxy):
        def output(self,payload):
            out=super().output(payload);ctx=json.loads(payload['messages'][-1]['content'])
            if ctx.get('observation',{}).get('id')==('a' if sideband=='selected' else 'c'):
                out['events']=None
                if sideband=='fake_binding': out['records'][0]['made_up_path']=['unowned_notice']
            return out
    def mutate(value):
        if sideband=='shopper_change':
            next(d for d in value['tools']if d['role']=='detail')['result_contract']={'shopper_path':['shopper_statement'],'shopper_quote':statement}
    client,events=run(candidate,monkeypatch,world,mutate,Failed)
    if sideband=='ordinary':
        assert world.purchases and chosen(world)['id']=='a', (world.calls,events)
        failed_at=next(i for i,c in enumerate(world.calls)if c['name']=='ReadItem' and c['args']['id']=='c')
        assert any(c['name']=='ReadItem'and c['args']['id']=='a'for c in world.calls[failed_at+1:])
    elif sideband=='selected':
        assert not world.purchases or chosen(world)['id']!='a'
    else:
        assert not world.purchases,(world.calls,events)


@pytest.mark.parametrize('fault', [None,'substantive','error'])
def test_bound_shopper_result_allows_null_error_without_discarding_siblings(candidate,monkeypatch,fault):
    declaration='reply is a fresh statement from the actual shopper.'
    class Wrapped(World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='AskShopper':
                result['observation']={'reply':'Yes.','error':None if fault!='error' else 'delivery uncertain'}
                if fault=='substantive':result['observation']['additional_requirement']='Delivery tomorrow is required.'
                self.observations[-1]=copy.deepcopy(result['observation']);self.results[-1]=copy.deepcopy(result)
            return result
    world=Wrapped(approval=True)
    next(t for t in world.tools if t['function']['name']=='AskShopper')['function']['description']+=' '+declaration
    def mutate(value):next(d for d in value['tools']if d['role']=='message')['result_contract']={'shopper_path':['reply'],'shopper_quote':declaration}
    _,events=run(candidate,monkeypatch,world,mutate)
    assert bool(world.purchases) is (fault is None),(world.calls,events)
