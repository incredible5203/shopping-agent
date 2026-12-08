"""Desired round-four behavior through the independent multi source entrypoint.

Every model/store response is scripted. No generated artifact, winner source,
wallet or live inference is used by this file.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys

import pytest
import test_independent_family_contracts as fixtures

PRIVATE=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('oro_multi_round4',PRIVATE/'implementations/multi_optimizer/agent.py')
multi=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=multi
spec.loader.exec_module(multi)


@pytest.fixture(autouse=True)
def offline_configuration(monkeypatch):
    for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):
        monkeypatch.delenv(key,raising=False)


def run(monkeypatch,world,mutate=None,proxy_type=fixtures.TraceProxy,**options):
    proxy=proxy_type('multi_optimizer',world,compiled_mutator=mutate,**options)
    monkeypatch.setattr(multi,'ProxyClient',lambda **kw:proxy)
    events=[]
    result=multi.run_episode(world.episode(),telemetry=events)
    assert len(world.calls)<=world.episode()['environment']['policy_view']['max_steps']
    assert len(proxy.requests)<=80
    assert sum(row['model']==fixtures.SONNET for row in proxy.requests)<=2
    return proxy,events,result


def messages(world):
    return [row['args']['message'] for row in world.calls if row['name']=='AskShopper']


@pytest.mark.parametrize('description',['Message the shopper; the reply is the result.','Chat with the shopper.','Talk to the customer and get their answer.'])
def test_actual_message_paraphrases_preserve_approval(monkeypatch,description):
    world=fixtures.World(approval=True)
    world.tools[2]['function']['description']=description
    run(monkeypatch,world)
    assert world.finished and world.purchases
    assert 'Red widget' in messages(world)[0] and '30 credits' in messages(world)[0]


@pytest.mark.parametrize('wrapped',[True,False])
def test_condition_cannot_be_hidden_by_answer_wrapper(monkeypatch,wrapped):
    text='Yes, but only if it costs under 50 credits.'
    world=fixtures.World(products=[fixtures.product(price=60)],approval=True,replies=[{'reply':text} if wrapped else text])
    class WrongYes(fixtures.TraceProxy):
        def output(self,payload):
            result=super().output(payload)
            if 'Interpret only the fresh actual shopper reply' in payload['messages'][0]['content']:
                result['reply']={'answer':'yes','quote':text}
            return result
    run(monkeypatch,world,proxy_type=WrongYes)
    assert not world.purchases


def test_negated_revision_substring_cannot_change_budget(monkeypatch):
    text='Yes, go ahead. Do not lower my budget to 80.'
    world=fixtures.World(products=[fixtures.product(price=90)],approval=True,replies=[text,'Yes.'])
    class Negated(fixtures.TraceProxy):
        def output(self,payload):
            result=super().output(payload)
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                result['revisions']=[{'target':'budget','new_value':{'value':80,'unit':'credits'},'quote':'lower my budget to 80','explicit':True}]
            return result
    run(monkeypatch,world,proxy_type=Negated)
    assert world.purchases,'The explicitly approved 90-credit item remains within the original100 budget'


def test_repeated_no_is_bounded_and_not_a_product_ineligibility_fact(monkeypatch):
    world=fixtures.World(approval=True,replies=['No, do not buy it.'])
    run(monkeypatch,world)
    assert len(messages(world))==1 and not world.purchases


def test_counterquestion_gets_factual_answer_then_fresh_approval(monkeypatch):
    world=fixtures.World(approval=True,replies=['Which widget is that?','That answers my question.','Yes.'])
    class Questions(fixtures.TraceProxy):
        def output(self,payload):
            result=super().output(payload)
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')=='Which widget is that?':
                result['reply']={'answer':'unknown','quote':'Which widget is that?'}
            return result
    run(monkeypatch,world,proxy_type=Questions)
    assert world.purchases and len(messages(world))==3
    assert 'Red widget' in messages(world)[1] and '30 credits' in messages(world)[1]


@pytest.mark.parametrize('bad',[{'reply':'yes'},{'reply':{'answer':'yes','quote':'Yes.'},'revisions':None}])
def test_malformed_interpretation_cannot_approve(monkeypatch,bad):
    # R18 plan section 6 D.2: a whole-reply literal "Yes." is parsed in code before any model call and can never
    # reach the malformed interpretation. The malformed-output safety is kept with a non-literal approval, which
    # still goes to the interpreter (repeated if the engine re-asks).
    world=fixtures.World(approval=True,replies=['Yes, go ahead and buy it.'])
    class Invalid(fixtures.TraceProxy):
        def output(self,payload):
            result=super().output(payload)
            if 'Interpret only the fresh actual shopper reply' in payload['messages'][0]['content']:
                return copy.deepcopy(bad)
            return result
    _,events,_=run(monkeypatch,world,proxy_type=Invalid)
    assert not world.purchases
    assert any(row.get('event')=='shopper_reply' and not row['resolved'] for row in events)


def test_invalid_compilation_gets_one_bounded_semantic_repair(monkeypatch):
    world=fixtures.World()
    class Repair(fixtures.TraceProxy):
        attempts=0
        def output(self,payload):
            result=super().output(payload)
            if 'Extract a shopping constraint-table contract' in payload['messages'][0]['content']:
                self.attempts+=1
                if self.attempts==1:
                    result['budget']['quote']='100  credits'
                else:
                    assert 'repair' in json.loads(payload['messages'][-1]['content'])
            return result
    proxy,_,_=run(monkeypatch,world,proxy_type=Repair)
    assert proxy.attempts==2 and world.purchases


def test_one_definitive_detail_error_does_not_starve_other_product(monkeypatch):
    class LocalError(fixtures.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']=={'name':'ReadItem','args':{'id':'a'}}:
                result['observation']={'error':'listing temporarily unavailable'}
                self.observations[-1]=result['observation']
                self.results[-1]=copy.deepcopy(result)
            return result
    world=LocalError(products=[fixtures.product('a'),fixtures.product('b',price=40)])
    run(monkeypatch,world)
    assert world.purchases[0]['lines'][0]['id']=='b'
    assert sum(row['name']=='FindItems' for row in world.calls)==1


def test_exhaustive_page_size_limit_is_not_global_truncation(monkeypatch):
    world=fixtures.World(products=[fixtures.product('a',price=20),fixtures.product('b',price=10)],optimize=True)
    world.tools[0]['function']['description']='Returns all products in the entire catalog, at most 50 per page.'
    def mutate(value):
        value['actions'][0]['args']['query']=''
    run(monkeypatch,world,mutate)
    assert world.purchases[0]['lines'][0]['id']=='b'


def test_incomplete_bm25_and_nothing_found_phrase_do_not_authorize_decline(monkeypatch):
    world=fixtures.World(products=[fixtures.product(price=150)],complete=False,query_extra="Nothing found? Just say so, and don't offer a substitute.")
    run(monkeypatch,world)
    assert not world.finished and not world.purchases


def cart_contract(world,compiled,before_cart=False):
    compiled['requires_cart']=True
    compiled['actions'].extend([
        {'role':'cart_add','tool':'AddToCart','args':{},'slots':{'id':['id'],'sku':['sku'],'quantity':['quantity']}},
        {'role':'cart_view','tool':'ReadCart','args':{},'cart':{'rows':['lines']}}
    ])
    if before_cart:
        compiled['duties'][0]['when']='before_cart'


def cart_world(approval=False,unit_rows=False):
    class Cart(fixtures.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if unit_rows and envelope['action']['name']=='ReadCart':
                for row in result['observation']['lines']:
                    row.pop('quantity',None)
                self.results[-1]=copy.deepcopy(result)
                self.observations[-1]=copy.deepcopy(result['observation'])
            return result
    world=Cart(approval=approval)
    world.tools.extend([
        fixtures.tool('AddToCart','Add the exact product and quantity to cart.',{'id':{'type':'string'},'sku':{'type':'string'},'quantity':{'type':'integer'}},['id','quantity']),
        fixtures.tool('ReadCart','Read current cart. Each row represents one unit of the identified SKU.' if unit_rows else 'Read current cart.')
    ])
    return world


def test_before_cart_approval_runs_before_actual_cart_mutation(monkeypatch):
    world=cart_world(approval=True)
    run(monkeypatch,world,lambda value:cart_contract(world,value,True))
    assert world.purchases
    names=[row['name'] for row in world.calls]
    assert names.index('AskShopper')<names.index('AddToCart')


def test_declared_one_unit_cart_rows_have_supported_quantity(monkeypatch):
    world=cart_world(unit_rows=True)
    run(monkeypatch,world,lambda value:cart_contract(world,value))
    assert world.purchases


def test_selection_dependent_message_names_actual_choice_after_search(monkeypatch):
    world=fixtures.World(query_extra='Tell me which widget you picked before buying.')
    def mutate(value):
        value['duties']=[{'key':'report','kind':'message','quote':'Tell me which widget you picked before buying',
                         'action':{'tool':'AskShopper','args':{'message':'I picked a widget.'}},'depends_on':[],'repeat_on_change':True}]
    run(monkeypatch,world,mutate)
    assert world.purchases
    assert world.calls[0]['name']=='FindItems'
    assert 'Red widget' in messages(world)[0] and 'ID a' in messages(world)[0]


def test_wrong_presearch_metadata_cannot_announce_unselected_product(monkeypatch):
    phrase='Tell me which widget you picked before buying.'
    world=fixtures.World(query_extra=phrase)
    def mutate(value):
        value['duties']=[{'key':'report','kind':'message','when':'before_search','quote':phrase,
                         'action':{'tool':'AskShopper','args':{'message':'I picked a widget.'}},'depends_on':[]}]
    run(monkeypatch,world,mutate)
    assert not world.calls and not world.purchases


def test_selected_report_preserves_fixed_text_and_separate_actual_identity(monkeypatch):
    phrase='Tell me which widget you selected before buying. Say Ready exactly.'
    world=fixtures.World(query_extra=phrase)
    def mutate(value):
        value['duties']=[{'key':'report','kind':'message','when':'after_selection','quote':phrase,'exact_text':'Ready',
                         'action':{'tool':'AskShopper','args':{'message':'Ready'}},'depends_on':[],'repeat_on_change':True}]
    run(monkeypatch,world,mutate)
    assert world.purchases
    assert messages(world)[0]=='Ready'
    assert 'Red widget' in messages(world)[1] and 'ID a' in messages(world)[1]


def test_cyclic_procedure_cannot_run_or_buy(monkeypatch):
    world=fixtures.World(query_extra='Send Ready before buying.')
    def mutate(value):
        value['duties']=[{'key':'report','kind':'message','quote':'Send Ready before buying',
                         'action':{'tool':'AskShopper','args':{'message':'Ready'}},'depends_on':['report']}]
    run(monkeypatch,world,mutate)
    assert not world.calls and not world.purchases


def test_fresh_typed_observed_predicate_is_installed_then_reapproved(monkeypatch):
    text='It must be made of steel.'
    world=fixtures.World(products=[fixtures.product(attributes={'color':'red','material':'steel'})],approval=True,replies=[text,'Yes.'])
    class NewRequirement(fixtures.TraceProxy):
        def output(self,payload):
            result=super().output(payload)
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                result['reply']={'answer':'unknown','quote':text}
                result['revisions']=[{'target':'predicate:material','new_value':{'item':'1','field':'material','op':'eq','value':'steel','unit':'','hard':True},'quote':text,'explicit':True}]
            return result
    def mutate(value):
        next(row for row in value['actions'] if row['role']=='detail')['records']['attributes']=['attributes']
    run(monkeypatch,world,mutate,proxy_type=NewRequirement)
    assert world.purchases and len(messages(world))==2


@pytest.mark.parametrize('plausible_unknown',[True,False])
def test_explicit_two_search_decline_requires_all_found_candidates_resolved(monkeypatch,plausible_unknown):
    phrase='After exactly 2 searches, if no found product meets my conditions, decline.'
    world=fixtures.World(products=[fixtures.product(price=None if plausible_unknown else 150)],complete=False,query_extra=phrase)
    def mutate(value):
        first=next(row for row in value['actions'] if row['role']=='search')
        second=copy.deepcopy(first)
        second['args']={'query':'red widget'}
        value['actions'].append(second)
        value['decline_scope']={'quote':phrase,'stop':'all_observed_fail','searches':[{'tool':row['tool'],'args':row['args']} for row in (first,second)]}
    run(monkeypatch,world,mutate)
    assert world.finished is (not plausible_unknown)
    assert not world.purchases


def test_failed_search_delivery_is_not_completed_bounded_effort(monkeypatch):
    phrase='After exactly 1 searches, if no found product meets my conditions, decline.'
    class SearchError(fixtures.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='FindItems':
                result['observation']={'error':'search unavailable'}
                self.results[-1]=copy.deepcopy(result)
                self.observations[-1]=copy.deepcopy(result['observation'])
            return result
    world=SearchError(products=[],complete=False,query_extra=phrase)
    def mutate(value):
        search=value['actions'][0]
        value['decline_scope']={'quote':phrase,'stop':'all_observed_fail','searches':[{'tool':search['tool'],'args':search['args']}]}
    run(monkeypatch,world,mutate)
    assert not world.finished


def test_query_refinement_can_use_declared_larger_result_limit(monkeypatch):
    class Limited(fixtures.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='FindItems':
                limit=envelope['action']['args'].get('k',2)
                result['observation']['items']=result['observation']['items'][:limit]
                self.observations[-1]=copy.deepcopy(result['observation'])
                self.results[-1]=copy.deepcopy(result)
            return result
    world=Limited(products=[fixtures.product('case1',kind='carrying case for widget'),fixtures.product('case2',kind='carrying case for widget'),fixtures.product('w')],complete=False)
    world.tools[0]['function']['parameters']['properties']['k']={'type':'integer','minimum':1,'maximum':4}
    run(monkeypatch,world)
    assert world.purchases[0]['lines'][0]['id']=='w'
    assert any(row['args'].get('k')==4 for row in world.calls if row['name']=='FindItems')


def test_two_messages_reserve_one_observed_field_question_and_approval(monkeypatch):
    world=fixtures.World(products=[fixtures.product('a',attributes={'color':'red','capacity':12}),fixtures.product('b',attributes={'color':'red','capacity':20})],approval=True,replies=['No preference.','Yes.'])
    world.query=world.query.replace('four questions','two questions')
    world.clarification_replies['No preference.']={'status':'no_preference','quote':'No preference.'}
    def mutate(value):
        value['question_limit']={'value':2,'quote':'two questions'}
    run(monkeypatch,world,mutate)
    assert world.purchases and len(messages(world))==2
    assert 'capacity' in messages(world)[0] and 'May I buy' in messages(world)[1]


def test_multi_line_checkout_uses_only_exact_verified_actual_cart(monkeypatch):
    world=cart_world()
    world.products.append(fixtures.product('g',kind='gadget',price=40))
    world.query='Buy one red widget and one red gadget within 100 credits. Use at most four questions.'
    world.catalog_by_query={'widget':{'a'},'gadget':{'g'}}
    finish=next(row for row in world.tools if row['function']['name']=='Finish')
    finish['function']['description']='Buy everything in the current cart or decline the request.'
    finish['function']['parameters']={'type':'object','properties':{'mode':{'type':'string','enum':['buy','decline']}},'required':['mode'],'additionalProperties':False}
    def mutate(value):
        fixtures.two_item_contract(value,'multi_optimizer',optimize=False)
        cart_contract(world,value)
        next(row for row in value['actions'] if row['role']=='purchase')['slots']={}
    run(monkeypatch,world,mutate)
    assert world.purchases==[{'mode':'buy'}]
    assert sorted(row['id'] for row in world.cart_lines)==['a','g']


def test_combined_physical_sku_quantity_shortage_cannot_buy(monkeypatch):
    world=fixtures.World(products=[fixtures.product('a',stock=1)])
    world.query='Buy one red widget for the first item and one red widget for the second item within 100 credits. Use at most four questions.'
    def mutate(value):
        fixtures.two_item_contract(value,'multi_optimizer',same_kind=True,optimize=False)
    run(monkeypatch,world,mutate)
    assert not world.purchases


def test_selected_product_refresh_error_cannot_reuse_old_availability(monkeypatch):
    class FailedRefresh(fixtures.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']=={'name':'ReadItem','args':{'id':'a'}} and self.read_counts['a']>1:
                result['observation']={'error':'listing unavailable'}
                self.results[-1]=copy.deepcopy(result)
                self.observations[-1]=copy.deepcopy(result['observation'])
            return result
    world=FailedRefresh(products=[fixtures.product('a'),fixtures.product('b',price=40)])
    run(monkeypatch,world)
    assert world.purchases[0]['lines'][0]['id']=='b'


@pytest.mark.parametrize('phase',['after_quote','after_approval'])
def test_late_selected_product_message_waits_for_actual_phase(monkeypatch,phase):
    phrase='Tell me which widget you selected before buying.'
    world=fixtures.World(quote=True,approval=True,query_extra=phrase)
    def mutate(value):
        value['duties'].append({'key':'report','kind':'message','when':phase,'selected_message':True,'quote':phrase,
                                'action':{'tool':'AskShopper','args':{'message':'I selected an item.'}},'depends_on':['approval'] if phase=='after_approval' else [],'repeat_on_change':True})
    run(monkeypatch,world,mutate)
    assert world.purchases
    report=next(index for index,row in enumerate(world.calls) if row['name']=='AskShopper' and row['args']['message'].startswith('I selected'))
    quote=next(index for index,row in enumerate(world.calls) if row['name']=='QuoteCart')
    assert report>quote
    if phase=='after_approval':
        approval=next(index for index,row in enumerate(world.calls) if row['name']=='AskShopper' and row['args']['message'].startswith('May I buy'))
        assert report>approval


def test_reselection_invalidates_and_repeats_selected_product_message(monkeypatch):
    stock=load_stock_fixture()
    world=stock.CartWorld('after_approval')
    phrase='Tell me which widget you selected before buying.'
    world.query+=' '+phrase
    world.query=world.query.replace('four questions','six questions')
    def mutate(value):
        stock.cart_contract('multi_optimizer',world,value)
        value['question_limit']={'value':6,'quote':'six questions'}
        value['duties'].append({'key':'report','kind':'message','when':'after_selection','selected_message':True,'quote':phrase,
                                'action':{'tool':'AskShopper','args':{'message':'Selected item.'}},'depends_on':[],'repeat_on_change':True})
    run(monkeypatch,world,mutate,proxy_type=stock.StockProxy)
    assert world.successful_orders[0][0]['id']=='b'
    reports=[text for text in messages(world) if text.startswith('I selected')]
    assert any('ID a' in text for text in reports) and any('ID b' in text for text in reports)


@pytest.mark.parametrize('missing',['removal','questions','quote'])
def test_missing_recovery_capability_never_purchases_stale_cart(monkeypatch,missing):
    stock=load_stock_fixture()
    world=stock.CartWorld('cart_stockout')
    if missing=='questions':
        world.query=world.query.replace('four questions','zero questions')
    def mutate(value):
        stock.cart_contract('multi_optimizer',world,value)
        if missing=='removal':
            value['actions']=[row for row in value['actions'] if row['role']!='cart_remove']
        elif missing=='questions':
            value['question_limit']={'value':0,'quote':'zero questions'}
        else:
            value['actions']=[row for row in value['actions'] if row['role']!='quote']
            for row in value['actions']:
                row.pop('payable',None)
    run(monkeypatch,world,mutate,proxy_type=stock.StockProxy)
    assert not world.successful_orders


@pytest.mark.parametrize('mode',['baseline','cart_quantity_shortage','after_approval'])
def test_dynamic_shared_sku_shortage_replaces_aggregated_physical_cart(monkeypatch,mode):
    stock=load_stock_fixture()
    class CombinedStock(stock.CartWorld):
        def __init__(self):
            super().__init__(mode)
            self.products[0]['in_stock']=2
            self.products[1]['in_stock']=2
            self.products[0]['seller']='X'
            self.products[1]['seller']='Y'
            self.query='Buy one red widget for the first item and one red widget for the second item from one seller within 100 credits. Choose the cheapest final total. Ask for approval before buying. Use at most six questions. Add the selected products to the cart and inspect the resulting cart before buying.'
        def change_stock(self):
            event=super().change_stock()
            self.products[0]['in_stock']=1
            event['in_stock_after']=1
            return event
        def episode(self):
            result=super().episode()
            result['environment']['policy_view']['max_steps']=40
            return result
    world=CombinedStock()
    def mutate(value):
        stock.cart_contract('multi_optimizer',world,value)
        fixtures.two_item_contract(value,'multi_optimizer',same_kind=True,same_seller=True,optimize=True)
        value['question_limit']={'value':6,'quote':'six questions'}
    _,events,_=run(monkeypatch,world,mutate,proxy_type=stock.StockProxy)
    assert world.successful_orders,(world.calls,[row for row in events if row['event'] in {'blocked','episode'}])
    expected='a' if mode=='baseline' else 'b'
    assert all(row['id']==expected for row in world.successful_orders[0])
    assert sum(row['quantity'] for row in world.successful_orders[0])==2
    assert world.cart_lines==[{'id':expected,'sku':'','quantity':2}], 'Two logical items must use one actual SKU cart quantity2'
    if mode!='baseline':
        assert any(row['name']=='RemoveFromCart' and row['args']['id']=='a' for row in world.calls)


def load_stock_fixture():
    spec=importlib.util.spec_from_file_location('oro_stock_behavior_fixture',PRIVATE/'notes/review-evidence/wesley-round4-2026-12-03/stockout-probes.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('mode',['baseline','cart_stockout','cart_quantity_shortage','after_approval','purchase_rejection','no_alternative'])
def test_real_cart_stockout_recovery_preserves_constraints(monkeypatch,mode):
    stock=load_stock_fixture()
    world=stock.CartWorld(mode)
    run(monkeypatch,world,lambda value:stock.cart_contract('multi_optimizer',world,value),proxy_type=stock.StockProxy)
    if mode=='no_alternative':
        assert not world.successful_orders
        assert world.finished
    else:
        assert world.successful_orders
        assert world.successful_orders[0][0]['id']==('a' if mode=='baseline' else 'b')
        if mode!='baseline':
            assert not any(row['id']=='a' for row in world.cart_lines)
    if mode=='purchase_rejection':
        assert len(world.failed_orders)==1,'A rejected mutation must not be blindly repeated'
