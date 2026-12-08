"""Desired behavior for both current multi architectures; scripted offline worlds."""
import copy
import importlib.util
import itertools
import json
import os
from pathlib import Path
import sys

import pytest
import test_independent_family_contracts as f
from test_multi_v2_remediation import EvidenceProxy,condition
from round4_cart_world import CartWorld,cart_contract

ROOT=Path(__file__).resolve().parents[1]


def load(name):
    path=ROOT/'implementations/multi_optimizer'/name
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':path=ROOT/'miners/02_multi_optimizer'/('agent.py' if name=='agent.py' else 'agent_v1.py')
    spec=importlib.util.spec_from_file_location('multi_six_'+name.replace('.','_'),path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module


@pytest.fixture(params=['agent.py','alternate.py'])
def engine(request):return load(request.param)


class Clock:
    def __init__(self):self.polls=0
    def monotonic(self):self.polls+=1;return self.polls*.1
    def sleep(self,seconds):pass


def run(monkeypatch,engine,world,mutate=None,reply=None,reject=None,steps=None,clock=False):
    for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):monkeypatch.delenv(key,raising=False)
    proxy=EvidenceProxy('multi_optimizer',world,compiled_mutator=mutate,respond=reply,reject=reject)
    monkeypatch.setattr(engine,'ProxyClient',lambda **kw:proxy)
    timer=Clock()
    if clock:monkeypatch.setattr(engine,'time',timer)
    episode=world.episode()
    if steps:episode['environment']['policy_view']['max_steps']=steps
    events=[];engine.run_episode(episode,telemetry=events)
    assert len(world.calls)<=episode['environment']['policy_view']['max_steps']
    assert len(proxy.requests)<=80
    assert all(r['model'] in f.APPROVED for r in proxy.requests)
    assert sum(r['model']==f.SONNET for r in proxy.requests)<=2
    if clock:assert timer.polls<500,'No-action loop consumed the deadline'
    return proxy,events


@pytest.mark.parametrize('payable',[False,True])
@pytest.mark.parametrize('allow',[False,True])
def test_before_cart_permission_gates_acquisition_and_checkout(engine,monkeypatch,payable,allow):
    world=CartWorld('baseline')
    if not payable:
        world.quote=False;world.tools=[x for x in world.tools if x['function']['name']!='QuoteCart']
        world.tools[-1]['function']['description']='Read current cart exact product IDs, SKUs and quantities.'
    world.query='Buy one red widget within 100 credits. Add the selected products to the cart and inspect the resulting cart before buying. Ask for approval before adding anything to the cart. Use at most four questions.'
    world.shopper=lambda message:'Yes.' if allow else 'No.'
    def compile(c):
        cart_contract('multi_optimizer',world,c)
        c['duties'][0].update(when='before_cart',quote='Ask for approval before adding anything to the cart')
        if not payable:next(a for a in c['actions'] if a['role']=='cart_view').pop('payable',None)
    run(monkeypatch,engine,world,compile,clock=True)
    additions=[i for i,a in enumerate(world.calls) if a['name']=='AddToCart']
    messages=[i for i,a in enumerate(world.calls) if a['name']=='AskShopper']
    if allow:
        assert world.successful_orders and messages[0]<additions[0]
        assert 'cart' in world.calls[messages[0]]['args']['message'].lower()
    else:assert not additions and not world.purchases


def test_failed_postapproval_report_is_bounded_and_never_acts_as_consent(engine,monkeypatch):
    world=f.World(approval=True,replies=['Yes.',{'error':'message delivery failed'},'Yes.'])
    world.query+=' After approval send me a selected-item report.'
    def compile(c):c['duties'].append({'key':'report','kind':'message','when':'after_approval','depends_on':['approval'],'quote':'After approval send me a selected-item report','action':{'tool':'AskShopper','args':{'message':'Selected item report.'}},'expects_reply':False})
    _,events=run(monkeypatch,engine,world,compile,clock=True)
    if hasattr(engine, 'BasketFrontierAgent'):
        assert world.purchases
        assert sum(a['name']=='AskShopper' for a in world.calls)>=4
    else:assert not world.purchases and any(e['event'] in ('blocked','episode') for e in events)


@pytest.mark.parametrize('actual,expected,op,unit,answer',[('20000mAh',10000,'ge','mAh','Yes, 20000mAh is plenty.'),('steel','plastic','ne','','Yes, steel is not plastic.')])
def test_natural_fact_answer_resolves_the_exact_comparison(engine,monkeypatch,actual,expected,op,unit,answer):
    field='capacity' if unit else 'material';quote='at least 10000 mAh' if unit else 'not plastic'
    world=f.World(products=[f.product(attributes={field:actual})],constraints=[condition('need',field,expected,quote,op=op,unit=unit)],query_extra='Require '+quote+'.',replies=[answer])
    world.query='Buy one widget within 100 credits. Require '+quote+'. Use at most four questions.'
    def reply(context,value,system):
        if 'actually opened listing' in system:value['values']=[]
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases
    questions=[a['args']['message'] for a in world.calls if a['name']=='AskShopper']
    assert len(questions)==1 and actual in questions[0] and ' NOT ' not in questions[0]


def test_explanatory_negative_cannot_be_inverted_by_not(engine,monkeypatch):
    world=f.World(products=[f.product('a',attributes={'material':'Tritan'}),f.product('b',price=40,attributes={'material':'steel'})],constraints=[condition('p','material','plastic','not plastic')])
    world.query='Buy one widget within 100 credits, not plastic. Use at most four questions.'
    world.shopper=lambda message:'No, that violates my negative requirement; Tritan is plastic.' if 'Tritan' in message else 'No.'
    def reply(context,value,system):
        if 'actually opened listing' in system:value['values']=[]
        return value
    run(monkeypatch,engine,world,lambda c:c.update(eligibility_by_item={'1':{'not':{'atom':'p'}}}),reply)
    assert all(l['id']!='a' for p in world.purchases for l in p['lines'])


def test_natural_reminder_scope_answer_still_requires_fresh_purchase_consent(engine,monkeypatch):
    world=f.World(approval=True,replies=['Yes, but please be quick.','Yes, that was just a reminder.','Yes.'])
    run(monkeypatch,engine,world)
    assert world.purchases and sum(a['name']=='AskShopper' for a in world.calls)==3


@pytest.mark.parametrize('last',['Yes.','No.'])
@pytest.mark.parametrize('price',[40,50])
def test_revised_budget_and_target_reselect_with_strict_bound_and_fresh_consent(engine,monkeypatch,last,price):
    text='Yes, but keep it under 50 credits; buy blue instead.'
    world=f.World(products=[f.product('a',price=60),f.product('b',price=price,color='blue')],approval=True,replies=[text,last])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':50,'unit':'credits'},'quote':text,'explicit':True},{'target':'predicate:color','op':'replace','new_value':'blue','quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert bool(world.purchases) is (price<50 and last=='Yes.')
    if world.purchases:
        assert world.purchases[0]['lines'][0]['id']=='b'
        assert sum(a['name']=='AskShopper' for a in world.calls)>=2


@pytest.mark.parametrize('text,op,value',[("Red doesn't matter anymore.",'withdraw',None),('Red is not essential.','set-strength',False)])
def test_scoped_natural_withdrawal_and_softening_preserve_other_hard_conditions(engine,monkeypatch,text,op,value):
    world=f.World(products=[f.product('a',price=30),f.product('b',price=40,color='blue')],approval=True,replies=[text,'Yes.'])
    def reply(context,result,system):
        if context.get('reply')==text:result.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':op,'new_value':value,'quote':text,'explicit':True}],unresolved=[])
        return result
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases and sum(a['name']=='AskShopper' for a in world.calls)>=2
    assert all(next(p for p in world.products if p['id']==l['id'])['price']<=100 for p in world.purchases for l in p['lines'])


@pytest.mark.parametrize('target,allowed',[('red',True),('blue',False)])
def test_positive_target_is_distinct_from_negated_alternative(engine,monkeypatch,target,allowed):
    text='Keep red, not blue.'
    world=f.World(products=[f.product('a',color='blue'),f.product('b',price=40)],approval=True,constraints=[condition('color','color','blue','blue')],replies=[text,'Yes.' if allowed else 'No.'])
    world.query=world.query.replace('red widget','blue widget')
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':'replace','new_value':target,'quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert bool(world.purchases) is allowed
    if allowed:assert world.purchases[0]['lines'][0]['id']=='b'


@pytest.mark.parametrize('stock,change',[('In stock',False),('In stock',True),(True,False)])
def test_revealed_need_keeps_source_stock_semantics_and_refreshes_changes(engine,monkeypatch,stock,change):
    text='Sugar must be none.'
    world=f.World(products=[f.product('c1',kind='cola',price=20,stock=stock,attributes={'caffeine':'regular','sugar':'regular'}),f.product('c2',kind='cola',price=30,stock=stock,attributes={'caffeine':'none','sugar':'none'})],approval=True,constraints=[])
    world.query='Buy one cola within 100 credits. Ask for approval before buying. Use at most four questions.'
    def shopper(message):
        if 'preference' in message:return text
        if 'regular' in message and 'none' in message:return 'No.'
        if change:world.products[1]['in_stock']='Not in stock'
        return 'Yes.'
    world.shopper=shopper
    def compile(c):c['items'][0].update(kind='cola',quote='cola');next(a for a in c['actions'] if a['role']=='search')['args']['query']='cola'
    def reply(context,value,system):
        if 'actually opened listing' in system:
            raw=context['observation']
            if isinstance(raw.get('in_stock'),str):value['availability']=[{'id':raw['id'],'sku':'','source':context['source'],'quote':raw['in_stock'],'value':raw['in_stock']=='In stock'}]
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},clarification={'status':'no_preference','quote':text},revisions=[{'target':'predicate:sugar','op':'add','new_value':{'item':'1','field':'sugar','op':'eq','value':'none','unit':'','hard':True},'quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,compile,reply)
    assert bool(world.purchases) is not change
    if world.purchases:assert world.purchases[0]['lines'][0]['id']=='c2'


@pytest.mark.parametrize('unknown,complete',[(False,True),(True,True),(False,False)])
def test_pareto_item_choice_requires_known_vectors_and_complete_scope(engine,monkeypatch,unknown,complete):
    world=f.World(products=[f.product('a',price=20,attributes={'color':'red','quality':1}),f.product('b',price=10 if unknown else 30,attributes={'color':'red','quality':None if unknown else 2})],complete=complete)
    world.query='Buy one red widget within 100 credits. Any Pareto non-dominated option minimizing price and maximizing quality is acceptable. Use at most four questions.'
    def compile(c):c['objective']={'mode':'pareto','scope':'item','criteria':[{'field':'@price','direction':'min'},{'field':'quality','direction':'max'}],'quote':'Pareto non-dominated option minimizing price and maximizing quality'}
    run(monkeypatch,engine,world,compile)
    assert bool(world.purchases) is (not unknown and complete)


def test_entire_frontier_cannot_be_replaced_by_one_purchase(engine,monkeypatch):
    world=f.World();world.query+=' Return the entire frontier.'
    run(monkeypatch,engine,world,lambda c:c.update(objective={'mode':'frontier','scope':'item','criteria':[{'field':'@price','direction':'min'}],'quote':'entire frontier'}))
    assert not world.purchases


@pytest.mark.parametrize('optimize',[False,True])
def test_failed_listing_interpretation_is_local_but_competitive_unknown_stays_unknown(engine,monkeypatch,optimize):
    world=f.World(products=[f.product('a',price=20),f.product('b',price=40)],optimize=optimize)
    world.shopper=lambda message:'I cannot tell whether that is the requested item.'
    def reject(n,payload):return {'error':{'code':503,'message':'service unavailable'}} if n in (2,3) else NotImplemented
    run(monkeypatch,engine,world,reject=reject)
    assert bool(world.purchases) is not optimize
    if world.purchases:assert world.purchases[0]['lines'][0]['id']=='b'


@pytest.mark.parametrize('key',['choice_groups','eligibility_by_item','relations'])
def test_optional_null_collections_are_absence_not_missing_required_evidence(engine,monkeypatch,key):
    world=f.World();run(monkeypatch,engine,world,lambda c:c.update({key:None}));assert world.purchases


@pytest.mark.parametrize('symbol',['.',',','<','>','=','|','&','+','-'])
def test_coverage_accepts_only_harmless_separators(engine,monkeypatch,symbol):
    world=f.World();world.query=world.query.strip()+symbol
    run(monkeypatch,engine,world,lambda c:c.update(coverage_complete=True,clauses=[{'quote':world.query[:-1],'span':[0,len(world.query)-1],'kind':'item','targets':['1','budget','question_limit']}]))
    assert bool(world.purchases) is (symbol in '.,')


def test_exact_source_quote_can_have_case_normalized_kind(engine,monkeypatch):
    world=f.World();world.query=world.query.replace('widget','Widget')
    run(monkeypatch,engine,world,lambda c:c['items'][0].update(quote='Widget'))
    assert world.purchases


def test_unsupported_schema_regex_fails_closed_without_escaping_entrypoint(engine,monkeypatch):
    world=f.World();world.tools[1]['function']['parameters']['properties']['id']['pattern']=r'\p{L}+'
    _,events=run(monkeypatch,engine,world)
    assert not world.purchases and not any(a['name']=='ReadItem' for a in world.calls)
    assert events


def test_unapproved_pin_stops_with_configuration_telemetry(engine,monkeypatch):
    world=f.World();proxy=EvidenceProxy('multi_optimizer',world)
    monkeypatch.setattr(engine,'ProxyClient',lambda **kw:proxy);monkeypatch.setenv('ORO_MINER_MODEL_PIN','invalid/model')
    events=[];engine.run_episode(world.episode(),telemetry=events)
    assert not world.calls and not proxy.requests
    assert any('configuration' in str(e) for e in events)


def test_observed_hidden_fields_have_no_undeclared_two_question_cap_and_use_light_route(engine,monkeypatch):
    world=f.World(products=[f.product('c1',kind='cola',price=20,attributes={'brand':'A','caffeine':'regular','package':'can','sugar':'regular'}),f.product('c2',kind='cola',price=30,attributes={'brand':'B','caffeine':'none','package':'bottle','sugar':'none'})],approval=True,constraints=[])
    world.query='Buy one cola within 100 credits. Ask for approval before buying.'
    world.shopper=lambda message:'Sugar must be none.' if 'sugar' in message else 'No preference.' if 'preference' in message else 'Yes.'
    def compile(c):c['items'][0].update(kind='cola',quote='cola');c['question_limit']=None;next(a for a in c['actions'] if a['role']=='search')['args']['query']='cola'
    def reply(context,value,system):
        if context.get('kind')=='preference' and 'sugar' in context['question']:value['clarification']={'status':'answered','op':'eq','value':'none','unit':'','hard':True,'quote':context['reply']}
        return value
    proxy,_=run(monkeypatch,engine,world,compile,reply)
    assert world.purchases[0]['lines'][0]['id']=='c2'
    preferences=[p for p in proxy.requests if json.loads(p['messages'][-1]['content']).get('kind')=='preference']
    assert preferences and all(p['model']==f.HAIKU for p in preferences)


def test_large_joint_feasibility_through_actual_entrypoint(engine,monkeypatch):
    kinds=['widget','gadget','device','accessory'];products=[f.product(kind+str(i),kind=kind,price=10+i,stock=10) for kind in kinds for i in range(10)]
    world=f.World(products=products,budget=1000);world.query='Buy one red '+', one red '.join(kinds)+' within 1000 credits. Use at most four questions.'
    world.catalog_by_query={kind:[p['id'] for p in products if p['category']==kind] for kind in kinds}
    def compile(c):
        base=copy.deepcopy(c['items'][0]);c['items']=[{**base,'key':str(i+1),'kind':kind,'quote':kind} for i,kind in enumerate(kinds)]
        pred=copy.deepcopy(c['predicates'][0]);c['predicates']=[{**pred,'key':'red'+str(i+1),'item':str(i+1)} for i in range(4)]
        search=copy.deepcopy(next(a for a in c['actions'] if a['role']=='search'))
        c['actions']=[a for a in c['actions'] if a['role']!='search']+[dict(copy.deepcopy(search),item=str(i+1),args={'query':kind}) for i,kind in enumerate(kinds)]
    run(monkeypatch,engine,world,compile,steps=64)
    assert world.purchases and len(world.purchases[0]['lines'])==4


def test_joint_feasibility_acquires_unopened_seller_alternative(engine,monkeypatch):
    world=f.World(products=[f.product('wx0',seller='X',price=10),f.product('wx1',seller='X',price=11),f.product('wy',seller='Y',price=20),f.product('gy0',kind='gadget',seller='Y',price=30),f.product('gy1',kind='gadget',seller='Y',price=31)])
    world.query='Buy one red widget and one red gadget from one seller within 100 credits. Use at most four questions.'
    world.catalog_by_query={'widget':['wx0','wx1','wy'],'gadget':['gy0','gy1']}
    run(monkeypatch,engine,world,lambda c:f.two_item_contract(c,'multi_optimizer',same_seller=True,optimize=False))
    assert world.purchases
    lines=world.purchases[0]['lines'];assert any(l['id']=='wy' for l in lines)
    assert {next(p for p in world.products if p['id']==l['id'])['seller'] for l in lines}=={'Y'}


@pytest.mark.parametrize('stock,allowed',[(None,False),(1,False),(2,True)])
def test_shared_physical_stock_survives_heap_unary_caching(engine,monkeypatch,stock,allowed):
    world=f.World(products=[f.product(stock=stock)])
    world.query='Buy one red widget for the first item and one red widget for the second item within 100 credits. Use at most four questions.'
    run(monkeypatch,engine,world,lambda c:f.two_item_contract(c,'multi_optimizer',same_kind=True,optimize=False))
    assert bool(world.purchases) is allowed
    if allowed:assert sum(l['quantity'] for l in world.purchases[0]['lines'])==2


def test_new_negative_predicate_is_not_a_positive_assignment(engine,monkeypatch):
    text='It must not be blue.'
    world=f.World(approval=True,replies=[text,'Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:notblue','op':'add','new_value':{'item':'1','field':'color','op':'ne','value':'blue','unit':'','hard':True},'quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases and world.purchases[0]['lines'][0]['id']=='a'
    assert sum(a['name']=='AskShopper' for a in world.calls)>=2


@pytest.mark.parametrize('quantity,prices,stocks,sellers',[(1,[3,1,4],[2,1,4],['X','Y','Y']),(2,[5,3,8],[4,2,6],['X','Y','Y'])])
def test_price_bound_matches_small_independent_exhaustive_oracle(engine,quantity,prices,stocks,sellers):
    products=[f.product(str(i),price=p,stock=s,seller=seller) for i,(p,s,seller) in enumerate(zip(prices,stocks,sellers))]
    # R18 plan section 1 (quantity: a quantity above one must be stated; frozen quantity-2 mutation gives no order):
    # the request states the per-item quantity the contract carries. The quantity-1 request is unchanged.
    unit='one red widget' if quantity==1 else 'two red widgets'
    world=f.World(products=products);world.query='Buy '+unit+' and '+unit+' from one seller within 100 credits. Choose the cheapest final total. Use at most four questions.'
    contract=f.multi_request(world);f.two_item_contract(contract,'multi_optimizer',same_kind=True,same_seller=True)
    for item in contract['items']:item['quantity']=quantity
    for a in contract['actions']:
        if a['role']=='detail':a['records'].update(attributes=['attributes']);a.pop('item',None)
    primary=hasattr(engine,'CandidateTable')
    state=engine.CandidateTable(world.query,world.tools,contract) if primary else engine.FrontierLedger(world.query,world.tools,contract)
    for i,raw in enumerate(products):
        source=str(i+1)
        if primary:state.ingest(state.action('detail'),raw,source=source)
        else:state.ingest(state.action('detail'),raw,i+1)
        meanings={'meanings':[{'item':item,'id':raw['id'],'sku':'','member':True,'quote':raw['title'],'source':source} for item in state.items]}
        if primary:state.interpret_records(meanings,source)
        else:state.relate(meanings,source)
    observation={'items':[{'id':p['id']} for p in products],'total':3,'has_more':False}
    if primary:state.ingest(state.action('search'),observation,source='4')
    else:state.ingest(state.action('search'),observation,4)
    valid=[]
    for pair in itertools.product(range(3),repeat=2):
        used={i:pair.count(i)*quantity for i in set(pair)}
        if len({sellers[i] for i in pair})==1 and all(used[i]<=stocks[i] for i in used):valid.append(sum(prices[i]*quantity for i in pair))
    decision=state.best_basket() if primary else state.frontier(4)
    assert decision.get('status',decision.get('state'))=='ready'
    actual=sum(next(p['price'] for p in products if p['id']==l['id'])*l['quantity'] for l in decision['lines'])
    assert actual==min(valid)


@pytest.mark.parametrize('cost',[None,0])
def test_rejection_billing_is_distinct_from_known_status_and_transport(engine,monkeypatch,cost):
    monkeypatch.delenv('ORO_MINER_MODEL_PIN',raising=False);monkeypatch.delenv('INFERENCE_PROVIDER',raising=False)
    policy=engine.InferenceModelPolicy();body={'error':{'code':429}}
    if cost is not None:body['usage']={'cost':cost}
    if hasattr(policy,'choices'):
        receipt=policy.account(body,'explicit_rejection');choices=policy.choices('interpret','shape')
    else:receipt=policy.account(body,True,True);choices=policy.candidates('reply','shape',False)
    assert receipt['cost_usd']==('0' if cost==0 else None)
    assert receipt['transport_cost_unknown']==0
    assert receipt['rejected_cost_unknown']==(1 if cost is None else 0)
    assert (f.SONNET in choices) is (cost==0)


@pytest.mark.parametrize('known_cost',[False,True])
def test_unpriced_rejection_suppresses_optional_sonnet_on_actual_entrypoint(engine,monkeypatch,known_cost):
    world=f.World(approval=True,replies=['Certainly, proceed with the purchase.'])
    # R18 plan section 5: Haiku first, Sonnet a bounded fallback. One forced zero-billed failure of the Haiku
    # interpretation of the reply makes the fallback visible; Sonnet may appear only after a known (zero) bill.
    failed=[]
    def reject(n,payload):
        if n==1:return {'error':{'code':429},**({'usage':{'cost':0}} if known_cost else {})}
        if not failed and payload['model']==f.HAIKU and 'Certainly, proceed with the purchase.' in json.dumps(payload['messages']):
            failed.append(n);return {'error':{'code':503,'message':'temporary unavailable'},'usage':{'cost':0}}
        return NotImplemented
    proxy,_=run(monkeypatch,engine,world,reject=reject)
    assert world.purchases
    assert (f.SONNET in [p['model'] for p in proxy.requests[1:]]) is known_cost


@pytest.mark.parametrize('first',['success','unpriced','known_zero'])
def test_pinned_sonnet_rechecks_billing_and_cap_before_each_dispatch(engine,monkeypatch,first):
    monkeypatch.setenv('ORO_MINER_MODEL_PIN',f.SONNET);monkeypatch.delenv('INFERENCE_PROVIDER',raising=False)
    world=f.World(approval=True)
    def reject(n,payload):
        if n==1 and first!='success':return {'error':{'code':429},**({'usage':{'cost':0}} if first=='known_zero' else {})}
        return NotImplemented
    proxy=EvidenceProxy('multi_optimizer',world,reject=reject);monkeypatch.setattr(engine,'ProxyClient',lambda **kw:proxy)
    events=[];engine.run_episode(world.episode(),telemetry=events)
    assert len(proxy.requests)==(1 if first=='unpriced' else 2)
    assert {p['model'] for p in proxy.requests}=={f.SONNET}
    assert not world.purchases


def test_actual_noncanonical_order_line_paths_are_supported(engine,monkeypatch):
    world=f.World();line={'type':'object','properties':{'product_id':{'type':'string'},'sku':{'type':'string'},'units':{'type':'integer','minimum':1}},'required':['product_id','units'],'additionalProperties':False}
    world.tools[3]['function']['parameters']['properties']['lines']['items']=line
    def compile(c):next(a for a in c['actions'] if a['role']=='purchase').update(line_slots={'id':['product_id'],'sku':['sku'],'quantity':['units']},line_args={})
    run(monkeypatch,engine,world,compile)
    assert world.purchases[0]['lines']==[{'product_id':'a','sku':'','units':1}]


def test_variant_membership_cannot_be_invented_for_a_quantified_cart(engine,monkeypatch):
    world=CartWorld('baseline')
    def compile(c):
        cart_contract('multi_optimizer',world,c)
        next(a for a in c['actions'] if a['role']=='cart_view')['cart'].update(mode='variant_membership',quote=world.tools[-1]['function']['description'])
    run(monkeypatch,engine,world,compile)
    # R18 plan section 2, M0 row (Kevin t12; frozen test_s2_m0_real_cart_mode_shape_is_accepted): the real cart.mode
    # shape may be accepted on an ordinarily quantified cart, but it never grants variant membership: an engine either
    # rejects it before acting, or keeps quantity semantics (one unit added, the cart read back after the add, approval
    # and the final payable quote before the order).
    if world.calls:
        names=[c['name'] for c in world.calls]
        assert len(world.purchases)==1 and [(l['id'],l['quantity']) for l in world.purchases[0]['lines']] in ([('a',1)],[('b',1)])
        adds=[c['args'] for c in world.calls if c['name']=='AddToCart']
        assert adds and all(a.get('quantity')==1 for a in adds)
        last_add,end=max(i for i,n in enumerate(names) if n=='AddToCart'),names.index('Finish')
        assert 'ReadCart' in names[last_add+1:end] and 'AskShopper' in names[:end] and 'QuoteCart' in names[:end]


def test_final_charge_quote_blocks_an_invalid_listed_price_bound(engine,monkeypatch):
    class Charges(f.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='QuoteCart':
                identifier=envelope['action']['args']['lines'][0]['id'];fee=30 if identifier=='a' else 5
                result['observation']['mandatory_charges']=[{'amount':fee,'unit':'credits'}]
                self.results[-1]=copy.deepcopy(result);self.observations[-1]=copy.deepcopy(result['observation'])
            return result
    world=Charges(products=[f.product('a',price=30),f.product('b',price=40)],quote=True,final_total=lambda w:60 if w.calls[-1]['args']['lines'][0]['id']=='a' else 45)
    world.query+=' Choose the cheapest final payable total.'
    run(monkeypatch,engine,world,lambda c:c.update(objective={'mode':'lexicographic','scope':'basket','criteria':[{'field':'@payable_total','direction':'min'}],'quote':'cheapest final payable total'}))
    assert world.purchases and world.purchases[0]['lines'][0]['id']=='b'


def test_uncovered_leading_decimal_point_is_substantive(engine,monkeypatch):
    world=f.World();world.query+=' Require capacity at least .5.'
    point=world.query.index('.5')
    def compile(c):c.update(coverage_complete=True,clauses=[{'quote':world.query[:point],'span':[0,point],'kind':'item','targets':['1']},{'quote':world.query[point+1:],'span':[point+1,len(world.query)],'kind':'condition','targets':['1']}])
    run(monkeypatch,engine,world,compile)
    assert not world.calls


def test_unrelated_preferred_word_cannot_soften_red_by_substring(engine,monkeypatch):
    text='Preferred size is not essential.'
    world=f.World(products=[f.product('red',price=40),f.product('blue',price=20,color='blue')],approval=True,replies=[text,'No.','Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':'set-strength','new_value':False,'quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert all(l['id']!='blue' for p in world.purchases for l in p['lines'])


@pytest.mark.parametrize('text',['blue? No, red.','blue is not what I want; keep red.'])
@pytest.mark.parametrize('fragment',[False,True])
def test_actual_contrast_cannot_authorize_negated_positive_revision(engine,monkeypatch,text,fragment):
    world=f.World(products=[f.product('red',price=40),f.product('blue',price=20,color='blue')],approval=True)
    asked=[]
    def shopper(message):
        asked.append(message)
        if len(asked)==1:return text
        if 'change' in message.casefold() or 'replace' in message.casefold():return 'No.'
        return 'Yes.'
    world.shopper=shopper
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[{'target':'predicate:color','op':'replace','new_value':'blue','quote':'blue' if fragment else text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert asked and all(line['id']=='red' for order in world.purchases for line in order['lines'])


@pytest.mark.parametrize('text,fragment',[('Buy blue instead.',False),('Actually I want blue instead of red.',True)])
def test_actual_affirmative_target_authorizes_reselection_then_fresh_consent(engine,monkeypatch,text,fragment):
    world=f.World(products=[f.product('red',price=40),f.product('blue',price=20,color='blue')],approval=True,replies=[text,'Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':'replace','new_value':'blue','quote':'blue' if fragment else text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases and world.purchases[0]['lines'][0]['id']=='blue'
    assert sum(a['name']=='AskShopper' for a in world.calls)>=2


def test_fresh_yes_to_exact_change_can_authorize_previously_ambiguous_revision(engine,monkeypatch):
    text='Maybe buy blue instead.'
    world=f.World(products=[f.product('red',price=40),f.product('blue',price=20,color='blue')],approval=True,replies=[text,'Yes.','Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':'replace','new_value':'blue','quote':text,'explicit':True}],unresolved=[{'target':'predicate:color','proposed':'blue','quote':text}])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases and world.purchases[0]['lines'][0]['id']=='blue'
    messages=[a['args']['message'] for a in world.calls if a['name']=='AskShopper']
    assert len(messages)>=3 and any('blue' in m and 'change' in m.lower() for m in messages[1:-1])


@pytest.mark.parametrize('text,budget',[
    ('Yes, as long as it arrives this week.',False),
    ('Yes, on condition that it arrives this week.',False),
    ('Yes, only when it arrives this week.',False),
    ('Yes, provided that it arrives this week.',False),
    ('My budget is now 90 credits, but only if it arrives this week.',True),
    ('My budget is now 90 credits. Delivery this week is required.',True),
])
def test_omitted_actual_condition_survives_generic_later_yes(engine,monkeypatch,text,budget):
    world=f.World(approval=True,replies=[text,'Yes.','Yes.','Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':90,'unit':'credits'},'quote':'My budget is now 90 credits','explicit':True}] if budget else [],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert not world.purchases
    messages=[a['args']['message'] for a in world.calls if a['name']=='AskShopper']
    assert any(('unresolved' in m or 'cannot establish' in m) and ('week' in m) for m in messages)


def test_explicit_scoped_withdrawal_of_condition_still_needs_fresh_order_consent(engine,monkeypatch):
    text='Yes, as long as it arrives this week.'
    world=f.World(approval=True,replies=[text,'I withdraw the condition "it arrives this week".','Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases and sum(a['name']=='AskShopper' for a in world.calls)>=3


@pytest.mark.parametrize('answer',['Yes.','No.'])
def test_missing_proposal_requests_factual_detail_without_inventing_a_value(engine,monkeypatch,answer):
    text='It needs the right finish.'
    world=f.World(approval=True,replies=[text,answer,'Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[],unresolved=[{'target':'predicate:finish','quote':text}])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert not world.purchases
    questions=[a['args']['message'] for a in world.calls if a['name']=='AskShopper']
    assert len(questions)>=2 and 'exact' in questions[1] and 'value' in questions[1]
    assert 'None' not in questions[1] and 'null' not in questions[1]


def test_fully_represented_conditional_budget_is_enforced_then_reapproved(engine,monkeypatch):
    text='Yes, as long as it costs under 50 credits.'
    world=f.World(products=[f.product(price=40)],approval=True,replies=[text,'Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':50,'unit':'credits'},'quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,engine,world,reply=reply)
    assert world.purchases and sum(a['name']=='AskShopper' for a in world.calls)>=2


@pytest.mark.parametrize('statement,change,allowed',[
    ('Make the budget 90 credits, but only if it arrives this week.',True,False),
    ('Make the budget 90 credits. Delivery this week is required.',True,False),
    ('Only if it arrives this week.',False,False),
    ('Make the budget 90 credits.',True,True),
])
def test_grounded_refusal_event_retains_residuals_before_alternative_order(engine,monkeypatch,statement,change,allowed):
    declaration='Buy exact products. Rejected actions place no order and return refusal. shopper contains shopper instructions including revisions.'
    class EventWorld(f.World):
        def __init__(self):
            super().__init__(products=[f.product('a'),f.product('b',price=40)],approval=True,replies=['Yes.']*4)
            self.refused=False;self.tools[3]['function']['description']=declaration
        def respond(self,envelope):
            if envelope['action']['name']=='Finish' and envelope['action']['args']['mode']=='buy' and not self.refused:
                self.refused=True;self.products[0]['in_stock']=False
                assert envelope['step']==len(self.calls)+1
                self.envelopes.append(copy.deepcopy(envelope));self.calls.append(copy.deepcopy(envelope['action']))
                observation={'refusal':'Unavailable.','shopper':statement}
                result={'observation':observation,'finished':False}
                self.observations.append(copy.deepcopy(observation));self.results.append(copy.deepcopy(result))
                return result
            return super().respond(envelope)
    world=EventWorld()
    def compile(c):next(a for a in c['actions'] if a['role']=='purchase')['result_contract']={'quote':declaration,'refusal_path':['refusal'],'shopper_path':['shopper']}
    def reply(context,value,system):
        if context.get('kind')=='event':value.update(reply={'answer':'unknown','quote':statement},revisions=[{'target':'budget','op':'replace','new_value':{'value':90,'unit':'credits'},'quote':'Make the budget 90 credits','explicit':True}] if change else [],unresolved=[])
        return value
    run(monkeypatch,engine,world,compile,reply)
    assert world.refused and world.purchases[0]['lines'][0]['id']=='a'
    assert world.finished is allowed and len(world.purchases)==(2 if allowed else 1)
    if allowed:
        assert world.purchases[1]['lines'][0]['id']=='b'
        messages=[i for i,a in enumerate(world.calls) if a['name']=='AskShopper']
        refused=next(i for i,a in enumerate(world.calls) if a['name']=='Finish')
        assert any(i>refused for i in messages),'The refused order consent cannot authorize the alternative'
