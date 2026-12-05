"""Independent mixed transaction interpreter, scripted actual entrypoints."""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import pytest
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_semantic_update import CoupledWorld, GroupedWorld, AcceptedUnfinishedWorld

BASE=Path(__file__).resolve().parents[1]

def load(name):
    path=BASE/'implementations/mixed_adaptive'/name
    spec=importlib.util.spec_from_file_location('mixed_review_'+name.replace('.','_'),path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module

@pytest.fixture
def alternate(monkeypatch):
    for key in ('INFERENCE_PROVIDER','ORO_MINER_MODEL_PIN','SANDBOX_MODEL'):
        monkeypatch.delenv(key,raising=False)
    return load('alternate.py')


def converted(world,snapshot):
    legacy_sources={key.removeprefix('s'):value for key,value in snapshot.get('sources',{}).items() if key!='query'}
    raw=world.compile({'sources':legacy_sources,'previous_plan':{'budget':snapshot.get('goals',{}).get('budget') if snapshot.get('goals') else None}})
    query=world.episode()['environment']['policy_view']['query']
    goals={'complete':True,'items':{str(item):{'kind':'item','generic':True,'quantity':quantity,'quote':'item'} for item,quantity in raw['expected_quantities'].items()},
        'tests':{row['id']:{**{key:value for key,value in row.items() if key in {'item','field','op','value','unit','hard','quote','reference'}},'item':str(row.get('item','1'))} for row in raw.get('requirements',[])},
        'logic':raw.get('eligibility_by_item',{}),'choices':raw.get('choice_groups',[]),'relations':raw.get('relations',[]),'fallbacks':raw.get('fallbacks',[]),
        'budget':raw['budget'],'budget_quote':query,'currency':raw['money_unit'],'same_seller':raw.get('same_seller',False),'questions_limit':raw.get('questions_limit'),
        'requires_cart':True,'requires_quote':True,'objective':{'kind':'none'},
        'duties':[{'id':row['identifier'],'effect':'message','approval':True,'repeat':row.get('repeat_on_change',False),'quote':row['quote']} for row in raw.get('procedures',[])]}
    if raw.get('voucher'):goals['voucher']={**raw['voucher'],'quote':query}
    functions={tool['function']['name']:tool['function'] for tool in world.tools}
    interfaces=[]
    mapping={'search':'discover','detail':'inspect','offer':'offer','cart_view':'cart_read','cart_add':'cart_insert','cart_remove':'cart_remove','message':'ask','buy':'purchase','decline':'decline','finish_only':'finish_only'}
    coupled=len(raw['expected_quantities'])>1 and hasattr(world,'target')
    for role in raw['roles']:
        if role['role'] not in mapping:continue
        name=role['tool'];effect=mapping[role['role']]
        if name not in functions:continue
        entry={'tool':name,'effect':effect,'when':role.get('when_args',{}),'quote':functions[name]['description'],'slots':{out:role[key] for out,key in [('id','id_path'),('sku','sku_path'),('quantity','quantity_path'),('item','item_path'),('lines','lines_path')] if role.get(key) is not None}}
        if effect=='ask':entry['slots']['message']=['message']
        if effect in {'discover','inspect','offer'}:
            entry['read']={'rows':['items'] if effect=='discover' else [],'id':['id'],'sku':['sku'],'title':['title'],'attributes':['attributes'],'price':['price'],'currency':['currency'],'stock':['in_stock'],'seller':['seller']}
        if effect=='discover':
            entry['scope']={'quote':functions[name]['description'],'total':['total'],'has_more':['has_more']};entry['item']='*'
        if effect in {'cart_read','cart_insert','cart_remove'}:
            entry['read']={'cart_lines':['cart'],'id':['id'],'sku':['sku'],'quantity':['quantity'],'currency':['currency'],'total':['total'],'complete':['complete'],'valid_through':['valid_through_step']}
            if coupled:entry['read']['item']=['item']
        result=functions[name].get('result_contract',{})
        if result:
            entry['result']={'quote':result['quote'],**{to:result[src] for to,src in [('refusal','refusal_path'),('accepted','accepted_path'),('shopper','shopper_path')] if src in result}}
        interfaces.append(entry)
    name,args=world.choose()
    action={'tool':name,'args':args,'optional':False}
    effect=next(row['effect'] for row in interfaces if row['tool']==name and all(args.get(key)==value for key,value in row.get('when',{}).items()))
    if effect in {'purchase','ask'} and world.cart:
        action['lines']=[{'id':row['id'],'sku':row.get('sku',''),'quantity':row['quantity'],'item':str(row.get('item','1'))} for row in world.cart]
    if effect=='cart_insert':
        action['lines']=[{'id':args['id'],'sku':args.get('sku',''),'quantity':args.get('quantity',1),'item':str(args.get('item','1'))}]
    if effect=='ask':action['question']={'kind':'approval','duty':'approval'}
    result={'interfaces':interfaces,'next':action}
    if not snapshot.get('goals'):result['goals']=goals
    return result


class TransactionProxy:
    def __init__(self,world):self.world=world;self.timeout=40
    def post_verbose(self,path,*,json_data):
        if path=='/environment/call':return SimpleNamespace(data=self.world.respond(json_data),error=None)
        self.world.requests.append(copy.deepcopy(json_data))
        snapshot=json.loads(json_data['messages'][-1]['content'])
        proposal=converted(self.world,snapshot)
        self.adapt(proposal,snapshot)
        body={'choices':[{'message':{'content':json.dumps(proposal)},'finish_reason':'stop'}],'model':json_data['model'],'usage':{'cost':0}}
        return SimpleNamespace(data=body,error=None)
    def adapt(self,proposal,snapshot):pass


def execute(module,world,monkeypatch,proxy_type=TransactionProxy):
    monkeypatch.setattr(module,'ProxyClient',lambda **kwargs:proxy_type(world))
    events=[];dialogue=module.run_episode(world.episode(),telemetry=events)
    return dialogue,events


@pytest.mark.parametrize('mode,expected',[('baseline','a'),('cart_stockout','b'),('after_approval','b'),('purchase_rejection','b'),('price_increase','b')])
def test_transaction_entrypoint_cart_recovery(alternate,monkeypatch,mode,expected):
    world=CartWorld(mode)
    dialogue,events=execute(alternate,world,monkeypatch)
    assert world.finished and world.bought==[expected],(world.calls,events[-5:])
    assert len(dialogue)==len(world.calls)<=28
    assert all(request['reasoning']==alternate.InferenceModelPolicy.OPENROUTER_CONTROLS[request['model']] for request in world.requests)


@pytest.mark.parametrize('reply',['Yes, but not red.','Only if under 50 credits.',{'answer':'Yes.','condition':'but not red'}])
def test_transaction_conditional_consent_never_orders(alternate,monkeypatch,reply):
    world=CartWorld(reply=reply)
    execute(alternate,world,monkeypatch)
    assert not world.bought


def test_transaction_grouped_components_preserve_true_branch(alternate,monkeypatch):
    world=GroupedWorld()
    execute(alternate,world,monkeypatch)
    assert world.finished and world.bought==['b']


def test_transaction_shared_sku_seller_voucher_budget_recovery(alternate,monkeypatch):
    world=CoupledWorld()
    execute(alternate,world,monkeypatch)
    assert world.finished and [line['id'] for line in world.bought]==['c','c']
    assert world.last_quote['total']==60


def test_transaction_accepted_without_finish_never_repeats_order(alternate,monkeypatch):
    world=AcceptedUnfinishedWorld()
    execute(alternate,world,monkeypatch)
    assert world.bought==['a']
    assert len([call for call in world.calls if call['name']=='Finish'])==1


class BudgetCutWorld(CartWorld):
    def __init__(self):super().__init__(reply='Actually my budget is now 20 credits.')
    def choose(self):
        if self.approval_step:return 'Finish',{'mode':'decline'}
        return super().choose()


class BudgetProxy(TransactionProxy):
    def adapt(self,proposal,snapshot):
        if not snapshot.get('goals') or snapshot['goals']['budget']==20:return
        source=next((key for key,row in snapshot['sources'].items() if row.get('role')=='shopper' and row.get('value')=='Actually my budget is now 20 credits.'),None)
        if source:proposal['updates']=[{'source':source,'quote':'Actually my budget is now 20 credits.','changes':[{'target':'budget','op':'replace','value':20}]}]


def test_transaction_real_budget_cut_retires_old_consent(alternate,monkeypatch):
    world=BudgetCutWorld()
    execute(alternate,world,monkeypatch,BudgetProxy)
    assert world.finished and not world.bought


def test_alternate_has_distinct_workflow_identity_and_no_engine_imports(alternate):
    text=(BASE/'implementations/mixed_adaptive/alternate.py').read_text()
    assert alternate.IMPLEMENTATION_ID=='mixed_adaptive.transaction_workflow.v10'
    assert all(name not in text for name in ('class LivePlan','class StrategyEngine','class DecisionEvidence','from strategy_engine','from mining_runtime'))
    assert len(text.encode())<900000


def ready(alternate):
    """Use actual world calls to build the state just before its first purchase."""
    world=CartWorld();workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view'])
    for _ in range(20):
        proposal=converted(world,workflow.snapshot());workflow.install(proposal);action=proposal['next']
        if action['tool']=='Finish':return world,workflow,action
        interface=workflow.safety(action)
        result=world.respond({'opaque_episode':'mixed-offline','step':workflow.step+1,'action':{'name':action['tool'],'args':action['args']}})
        workflow.observe(action,interface,result['observation'],result['finished'])
    raise AssertionError('fixture never became ready')


def test_dispatched_arguments_cannot_hide_behind_another_product_proof(alternate,monkeypatch):
    class SwapProof(TransactionProxy):
        def adapt(self,proposal,snapshot):
            action=proposal['next']
            if action['tool']=='Finish' and action['args'].get('mode')=='buy':action['args']['id']='b'
    world=CartWorld();execute(alternate,world,monkeypatch,SwapProof)
    assert not world.bought and not any(call['name']=='Finish' for call in world.calls)


def test_insert_arguments_cannot_hide_behind_another_product_proof(alternate,monkeypatch):
    class SwapProof(TransactionProxy):
        def adapt(self,proposal,snapshot):
            if proposal['next']['tool']=='AddToCart':proposal['next']['args']['id']='b'
    world=CartWorld();execute(alternate,world,monkeypatch,SwapProof)
    assert not world.cart and not world.bought


def test_approval_is_rendered_from_verified_proposition(alternate,monkeypatch):
    class UnrelatedText(TransactionProxy):
        def adapt(self,proposal,snapshot):
            if proposal['next']['tool']=='AskShopper':proposal['next']['args']['message']='What color do you like?'
    world=CartWorld();execute(alternate,world,monkeypatch,UnrelatedText)
    assert world.finished and world.bought==['a']
    messages=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert len(messages)==1
    assert messages[0].startswith(f"May I buy 1 x {world.rows['a']['title']} ")
    assert '(a, item 1)' in messages[0] and messages[0].endswith(' for 30 credits?')
    assert 'color' in messages[0] and 'red' in messages[0]


@pytest.mark.parametrize('reply',['No, thanks.','Yes if cheap.','No need to buy it.','No worries, but confirm the price?'])
def test_reply_boundaries_do_not_turn_withdrawal_or_conditions_into_consent(alternate,reply):
    assert alternate.sentence_vote(reply) is (False if reply=='No, thanks.' else None)


@pytest.mark.parametrize('literal,recovered',[('No order was placed because the selected item is out of stock.',True),('The receipt failed; an order may have been placed.',False),('This does not mean no order was placed.',False),('It is false that no order was placed.',False)])
def test_literal_no_effect_and_unknown_effect_on_real_controller(alternate,monkeypatch,literal,recovered):
    from test_mixed_v2_remediation import LiteralRefusalWorld
    world=LiteralRefusalWorld(literal);execute(alternate,world,monkeypatch)
    assert world.bought==(['b'] if recovered else []) and world.finished is recovered
    assert world.failed_orders==['a']


def test_quantityless_one_unit_mutation_and_observed_cart(alternate,monkeypatch):
    from test_mixed_v2_remediation import SingularWorld
    class SingularProxy(TransactionProxy):
        def adapt(self,proposal,snapshot):
            action=proposal['next']
            if action['tool']=='AddToCart':action['lines'][0]['quantity']=1
    world=SingularWorld();execute(alternate,world,monkeypatch,SingularProxy)
    assert world.finished and world.bought==['a']


def test_revision_transaction_is_atomic_fresh_and_field_scoped(alternate):
    world,workflow,action=ready(alternate)
    workflow.documents['s20']={'role':'shopper','value':'Actually my budget is now 80 credits.','step':20}
    workflow.reduce({'source':'s20','quote':'Actually my budget is now 80 credits.','changes':[{'target':'budget','op':'replace','value':80}]})
    before=copy.deepcopy(workflow.goals)
    workflow.documents['s19']={'role':'shopper','value':'Actually my budget is now 90 credits.','step':19}
    with pytest.raises(alternate.ContractError,match='older'):
        workflow.reduce({'source':'s19','quote':'Actually my budget is now 90 credits.','changes':[{'target':'budget','op':'replace','value':90}]})
    assert workflow.goals==before and workflow.approved is None
    workflow.documents['s21']={'role':'shopper','value':'Actually my budget is now 70 credits.','step':21}
    with pytest.raises(alternate.ContractError):
        workflow.reduce({'source':'s21','quote':'Actually my budget is now 70 credits.','changes':[{'target':'budget','op':'replace','value':70},{'target':'test:missing','op':'replace','value':'blue'}]})
    assert workflow.goals==before
    workflow.documents['seller']={'role':'store','value':'Actually my budget is now 200 credits.','step':22}
    with pytest.raises(alternate.ContractError):workflow.reduce({'source':'seller','quote':'Actually my budget is now 200 credits.','changes':[{'target':'budget','value':200}]})
    assert workflow.goals==before


def test_soft_atom_cannot_be_an_or_escape_from_a_mandatory_rule(alternate):
    world=CartWorld();query='Prefer red. It must be cotton. Buy one item under 100 credits.'
    policy=world.episode()['environment']['policy_view'];policy['query']=query
    workflow=alternate.TransactionWorkflow(policy)
    proposal=converted(world,workflow.snapshot());proposal['goals'].update(budget_quote=query)
    proposal['goals']['tests']={'red':{'item':'1','field':'color','value':'red','hard':False,'quote':'Prefer red.'},'cotton':{'item':'1','field':'material','value':'cotton','hard':True,'quote':'It must be cotton.'}}
    proposal['goals']['logic']={'1':{'any':[{'atom':'red'},{'atom':'cotton'}]}}
    with pytest.raises(alternate.ContractError,match='hard atoms'):workflow.install(proposal)


@pytest.mark.parametrize('operator',['<','>','=','|','&','+','-'])
def test_clause_ledger_cannot_drop_meaningful_operator(alternate,operator):
    world=CartWorld();workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view'])
    proposal=converted(world,workflow.snapshot());goals=proposal['goals']
    query=workflow.query+' '+operator
    workflow.query=query;workflow.documents['query']['value']=query
    goals['clauses']=[{'quote':query[:-2],'kind':'hard'}]
    with pytest.raises(alternate.ContractError,match='omitted'):workflow.install(proposal)


def test_unresolved_ledger_and_inventory_are_independent(alternate):
    world=CartWorld();workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view'])
    proposal=converted(world,workflow.snapshot());proposal['goals']['coverage_complete']=False
    workflow.install(proposal)
    assert workflow.goals is not None
    for flag in ('request_complete','request_coverage_complete','clause_coverage_complete'):
        workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view'])
        proposal=converted(world,workflow.snapshot());proposal['goals'][flag]=False
        with pytest.raises(alternate.ContractError,match='incomplete'):workflow.install(proposal)


def test_scoped_revision_confirmation_retains_exact_proposition(alternate):
    world,workflow,_=ready(alternate)
    action={'tool':'AskShopper','args':{'message':'Keep the old budget?'},'question':{'kind':'revision','changes':[{'target':'budget','op':'replace','value':80}]}}
    interface=workflow.safety(action)
    assert 'from 100 to 80 credits' in action['args']['message']
    workflow.observe(action,interface,'Yes, please change it.',False)
    assert workflow.goals['budget']==80 and workflow.approved is None


def test_read_duty_requires_exact_action_and_cannot_be_acknowledged_by_a_property(alternate):
    world=CartWorld();workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view'])
    proposal=converted(world,workflow.snapshot());duty={'id':'read-first','effect':'read','tool':'ReadItem','args':{'id':'a'},'quote':'Buy one red item','before':['discover']}
    proposal['goals']['duties'].append(duty);workflow.install(proposal)
    with pytest.raises(alternate.ContractError,match='prerequisite'):workflow.safety(proposal['next'])
    action={'tool':'ReadItem','args':{'id':'a'},'duty':'read-first'};interface=workflow.safety(action)
    result=world.respond({'opaque_episode':'mixed-offline','step':1,'action':{'name':'ReadItem','args':{'id':'a'}}});workflow.observe(action,interface,result['observation'],False)
    assert 'read-first' in workflow.duties_done
    assert workflow.safety(proposal['next'])['effect']=='discover'
    with pytest.raises(alternate.ContractError):workflow.safety({'tool':'AskShopper','args':{'message':'Favorite color?'},'question':{'kind':'property','item':'1','field':'color','duty':'approval'}})


def test_unknown_cost_specialist_cap_and_nonthinking_controls(alternate,monkeypatch):
    policy=alternate.InferenceModelPolicy()
    body=policy.request(policy.LIGHT,{'thinking':True,'extra_body':{'reasoning':True},'reasoning_effort':'high'})
    assert body['reasoning']=={'enabled':False} and 'thinking' not in body and 'extra_body' not in body
    with pytest.raises(alternate.ContractError):policy.receive(policy.LIGHT,None)
    assert policy.SPECIALIST not in policy.options(repair=True)
    monkeypatch.setenv('ORO_MINER_MODEL_PIN',policy.SPECIALIST)
    pin=alternate.InferenceModelPolicy()
    for _ in range(2):assert pin.options()==[pin.SPECIALIST];pin.request(pin.SPECIALIST,{})
    assert pin.options()==[]
    monkeypatch.setenv('INFERENCE_PROVIDER','unsupported')
    with pytest.raises(alternate.ContractError):alternate.InferenceModelPolicy()


def test_accepted_order_then_separate_nonordering_finish(alternate,monkeypatch):
    from test_mixed_v2_remediation import SeparateFinishWorld
    world=SeparateFinishWorld();execute(alternate,world,monkeypatch)
    assert world.finished and world.bought==['a'] and world.calls[-1]=={'name':'End','args':{}}
    assert len([row for row in world.calls if row['name']=='Finish'])==1


def test_combined_terminal_enum_cannot_reverse_business_outcome(alternate):
    world=CartWorld();workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view'])
    proposal=converted(world,workflow.snapshot())
    for interface in proposal['interfaces']:
        if interface['effect']=='purchase':interface['when']={'mode':'decline'}
    with pytest.raises(alternate.ContractError,match='actual business outcome'):workflow.install(proposal)


def test_exact_variants_preserve_parent_facts_without_parent_only_stock_refresh(alternate):
    world=CartWorld();workflow=alternate.TransactionWorkflow(world.episode()['environment']['policy_view']);proposal=converted(world,workflow.snapshot());workflow.install(proposal)
    interface=next(row for row in workflow.interfaces if row['effect']=='inspect' and row['tool']=='ReadItem')
    interface['read'].update(variants=['variants'],variant_sku=['sku'],variant_price=['price'],variant_stock=['in_stock'])
    action={'tool':'ReadItem','args':{'id':'a'}}
    workflow.observe(action,interface,{'id':'a','title':'Red item','attributes':{'color':'red'},'currency':'credits','seller':'S','variants':[{'sku':'red-small','price':30,'in_stock':2}]},False)
    key=('a','red-small');assert workflow.eligible('1',key) is True and workflow.listings[key]['stock']==2
    before=workflow.listings[key]['step']
    interface['read'].pop('variants')
    workflow.observe(action,interface,{'id':'a','attributes':{'color':'red'},'price':30,'in_stock':9,'currency':'credits'},False)
    assert workflow.listings[key]['step']==before and workflow.listings[key]['stock']==2


def test_isolated_keyword_cannot_strip_real_condition_or_softhen_unrelated_rule(alternate):
    world,workflow,_=ready(alternate)
    workflow.documents['s20']={'role':'shopper','value':'If it is cheap, LED only.','step':20}
    before=copy.deepcopy(workflow.goals)
    with pytest.raises(alternate.ContractError,match='conditional'):
        workflow.reduce({'source':'s20','quote':'LED only.','changes':[{'target':'test:tech','op':'add','value':{'item':'1','field':'technology','value':'LED','hard':True,'quote':'LED only.'}}]})
    workflow.documents['s21']={'role':'shopper','value':'I still require red. I prefer a long cable.','step':21}
    with pytest.raises(alternate.ContractError,match='target condition'):
        workflow.reduce({'source':'s21','quote':'I prefer a long cable.','changes':[{'target':'test:requested-color','op':'strength','value':False}]})
    assert workflow.goals==before
