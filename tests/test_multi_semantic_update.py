"""Stage A behavior of our current multi source; all inference/tools are scripted."""
import copy
import importlib.util
import json
from pathlib import Path
import sys

import pytest
import test_independent_family_contracts as f
from round4_cart_world import CartWorld, StockProxy, cart_contract

spec=importlib.util.spec_from_file_location('oro_multi_semantic',Path(__file__).resolve().parents[1]/'implementations/multi_optimizer/agent.py')
multi=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=multi
spec.loader.exec_module(multi)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):
        monkeypatch.delenv(key,raising=False)


class SemanticProxy(StockProxy):
    def output(self,payload):
        context=json.loads(payload['messages'][-1]['content'])
        if context.get('kind')=='preference':
            return {'reply':{'answer':'unknown','quote':str(context['reply'])},'revisions':[],'unresolved':[],
                    'clarification':{'status':'no_preference','quote':str(context['reply'])}}
        value=super().output(payload)
        if 'Extract a shopping constraint-table contract' in payload['messages'][0]['content']:
            for action in value['actions']:
                if action['role']=='detail':
                    action['records']['attributes']=['attributes']
                    action.pop('item',None)  # ReadItem accepts every product ID.
        return value


def run(monkeypatch,world,mutate=None,proxy_type=SemanticProxy):
    if world.shopper is None:
        index=[0]
        def shopper(message):
            if 'preference' in message.casefold():return 'No preference.'
            reply=world.replies[min(index[0],len(world.replies)-1)]
            index[0]+=1
            return reply
        world.shopper=shopper
    proxy=proxy_type('multi_optimizer',world,compiled_mutator=mutate)
    monkeypatch.setattr(multi,'ProxyClient',lambda **kw:proxy)
    events=[]
    multi.run_episode(world.episode(),telemetry=events)
    assert len(world.calls)<=world.episode()['environment']['policy_view']['max_steps']
    assert len(proxy.requests)<=80
    assert sum(row['model']==f.SONNET for row in proxy.requests)<=2
    return proxy,events


def predicate(key,field,value,quote,op='eq',item='1',**extra):
    return {'key':key,'id':key,'item':item,'field':field,'op':op,'value':value,'unit':'','hard':True,'quote':quote,**extra}


def chosen(world):
    assert world.purchases
    return world.purchases[-1]['lines']


def formula_world(rows):
    constraints=[predicate('red','color','red','red'),predicate('blue','color','blue','blue'),
                 predicate('cotton','material','cotton','cotton'),predicate('linen','material','linen','linen')]
    world=f.World(products=rows,constraints=constraints)
    world.query='Buy one widget, either red cotton or blue linen, within 100 credits. Use at most four questions.'
    return world


def formula_contract(contract):
    contract['eligibility_by_item']={'1':{'any':[{'all':[{'atom':'red'},{'atom':'cotton'}]},
                                                   {'all':[{'atom':'blue'},{'atom':'linen'}]}]}}


@pytest.mark.parametrize('color,material,allowed',[('red','cotton',True),('blue','linen',True),('red','linen',False),('blue','cotton',False)])
def test_grouped_alternatives_preserve_coupling_through_entrypoint(monkeypatch,color,material,allowed):
    world=formula_world([f.product(color=color,attributes={'color':color,'material':material})])
    run(monkeypatch,world,formula_contract)
    assert bool(world.purchases) is allowed


def test_one_complete_or_branch_does_not_require_the_other_unknown_branch(monkeypatch):
    world=formula_world([f.product(attributes={'color':'red','material':'cotton'})])
    world.constraints[1]['field']='unobserved_component'
    run(monkeypatch,world,formula_contract)
    assert chosen(world)[0]['id']=='a'


@pytest.mark.parametrize('value,allowed',[(False,True),(True,False),(None,False)])
def test_compound_not_keeps_missing_unknown(monkeypatch,value,allowed):
    world=f.World(products=[f.product(attributes={} if value is None else {'coated':value})],constraints=[predicate('coated','coated',True,'coated')])
    world.query='Buy one widget that is not coated within 100 credits. Use at most four questions.'
    run(monkeypatch,world,lambda c:c.update(eligibility_by_item={'1':{'not':{'atom':'coated'}}}))
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('both',[False,True])
def test_item_cardinality_is_not_flattened_into_buying_every_alternative(monkeypatch,both):
    world=f.World(products=[f.product('a'),f.product('b',kind='gadget')],constraints=[])
    world.query='Buy one widget and gadget within 100 credits. Use at most four questions.' if both else 'Buy exactly one of one widget or one gadget within 100 credits. Use at most four questions.'
    def mutate(c):
        c['items'].append({'key':'2','kind':'gadget','quote':'gadget','quantity':1,'generic':False})
        c['actions'][0]['args']['query']=''
        if not both:c['choice_groups']=[{'id':'one','items':['1','2'],'min':1,'max':1,'quote':'exactly one of one widget or one gadget'}]
    run(monkeypatch,world,mutate)
    assert len(chosen(world))==(2 if both else 1)


@pytest.mark.parametrize('connected,allowed',[(True,True),(False,False),(None,False)])
def test_selected_compatibility_requires_actual_scoped_fields(monkeypatch,connected,allowed):
    rows=[f.product('a',attributes={'connector':7}),f.product('b',kind='gadget',attributes={} if connected is None else {'input':7 if connected else 8})]
    world=f.World(products=rows,constraints=[])
    world.query='Buy one widget and one gadget; connector must match input. Budget 100 credits. Use at most four questions.'
    def mutate(c):
        c['items'].append({'key':'2','kind':'gadget','quote':'gadget','quantity':1,'generic':False})
        c['actions'][0]['args']['query']=''
        c['relations']=[{'id':'pair','left':{'item':'1','field':'connector'},'op':'eq','right':{'item':'2','field':'input'},'quote':'connector must match input','hard':True}]
    run(monkeypatch,world,mutate)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('preferred,complete,expected',[(True,True,'a'),(False,True,'b'),(False,False,None)])
def test_ordered_fallback_requires_proven_higher_tier_unavailability(monkeypatch,preferred,complete,expected):
    rows=[f.product('a',stock=preferred,attributes={'model':'A','color':'red'}),
          f.product('b',attributes={'model':'A','color':'blue'}),f.product('c',price=10,attributes={'model':'B','color':'blue'})]
    world=f.World(products=rows,complete=complete,constraints=[predicate('model','model','A','model A'),predicate('red','color','red','red')])
    world.query='Buy one widget within 100 credits. Prefer red model A, then another color of model A, then another model. Use at most four questions.'
    def mutate(c):
        c['actions'][0]['args']['query']=''
        c['fallbacks']=[{'item':'1','quote':'Prefer red model A, then another color of model A, then another model','tiers':[{'conditions':['model','red']},{'conditions':['model']},{'conditions':[]}]}]
    run(monkeypatch,world,mutate)
    assert (chosen(world)[0]['id'] if world.purchases else None)==expected


@pytest.mark.parametrize('fault',['gap','incomplete','unresolved','wrong_span','unknown_atom','empty_group','bad_cardinality','wrong_authority'])
def test_invalid_semantic_contract_never_uses_complete_flag_as_proof(monkeypatch,fault):
    world=f.World()
    def mutate(c):
        if fault=='gap':c.update(coverage_complete=True,clauses=[{'span':[0,3],'quote':'Buy','kind':'item','targets':['1']}])
        elif fault=='incomplete':c['coverage_complete']=False
        elif fault=='unresolved':c['clauses']=[{'span':[0,len(world.query)],'quote':world.query,'kind':'unresolved','targets':[]}]
        elif fault=='wrong_span':c['clauses']=[{'span':[0,3],'quote':'red','kind':'condition','targets':['color']}]
        elif fault=='unknown_atom':c['eligibility_by_item']={'1':{'atom':'missing'}}
        elif fault=='empty_group':c['eligibility_by_item']={'1':{'any':[]}}
        elif fault=='bad_cardinality':c['choice_groups']=[{'items':['1'],'min':True,'max':1,'quote':'red'}]
        else:next(a for a in c['actions'] if a['role']=='purchase')['result_contract']={'quote':world.tools[3]['function']['description'],'shopper_path':['seller']}
    run(monkeypatch,world,mutate)
    assert not world.calls


def test_complete_clause_spans_preserve_the_final_negative_rule(monkeypatch):
    world=f.World(products=[f.product('a'),f.product('b',color='blue')],constraints=[predicate('notred','color','red','not red',op='ne')])
    world.query='Buy one widget within 100 credits. Use at most four questions. It must be not red.'
    def mutate(c):
        c['coverage_complete']=True
        first=world.query.index('It must')
        c['clauses']=[{'span':[0,first],'quote':world.query[:first],'kind':'item','targets':['1','budget']},
                      {'span':[first,len(world.query)],'quote':world.query[first:],'kind':'condition','item':'1','targets':['notred']}]
    run(monkeypatch,world,mutate)
    assert chosen(world)[0]['id']=='b'


RESULT_DESCRIPTION='Buy the exact selected cart or decline. Rejected actions place no order and return refusal. The shopper field contains the shopper instructions, including revisions.'


class RefusalWorld(CartWorld):
    def __init__(self,mode='stock',statement=None):
        super().__init__('baseline')
        self.mode=mode; self.statement=statement; self.rejections=0
        self.tools[3]['function']['description']=RESULT_DESCRIPTION
    def respond(self,envelope):
        if envelope['action']['name']=='Finish' and not self.rejections:
            self.rejections+=1
            if self.mode=='stock':self.products[0]['in_stock']=False
            observation={'observation':{'success':True},'refusal':['The attempted action was rejected.']}
            if self.statement:observation['shopper']=self.statement
            return self.record_custom(envelope,observation)
        return super().respond(envelope)


def result_contract(world,trusted=True,shopper=False):
    def mutate(c):
        cart_contract('multi_optimizer',world,c)
        if trusted:
            for action in c['actions']:
                if action['role'] in {'purchase','decline'}:
                    action['result_contract']={'quote':RESULT_DESCRIPTION,'refusal_path':['refusal']}
                    if shopper:action['result_contract'].update(shopper_path=['shopper'],shopper_quote=RESULT_DESCRIPTION)
    return mutate


@pytest.mark.parametrize('trusted',[True,False])
def test_nonerror_refusal_requires_declared_effect_before_recovery(monkeypatch,trusted):
    world=RefusalWorld()
    run(monkeypatch,world,result_contract(world,trusted))
    assert bool(world.successful_orders) is trusted
    assert world.rejections==1
    if trusted:
        assert world.successful_orders[0][0]['id']=='b'
        assert any(row['name']=='RemoveFromCart' and row['args']['id']=='a' for row in world.calls)
        assert sum(row['name']=='AskShopper' for row in world.calls)>=2


@pytest.mark.parametrize('operation',['replace','withdraw','set-strength'])
def test_nested_shopper_update_is_atomic_scoped_and_invalidates_old_consent(monkeypatch,operation):
    text={'replace':'My budget is now 80 credits.','withdraw':'Drop the color requirement.','set-strength':'I prefer red; color is optional.'}[operation]
    world=RefusalWorld(mode='revision',statement=text)
    class Proxy(SemanticProxy):
        def output(self,payload):
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('kind')=='event':
                row={'target':'budget' if operation=='replace' else 'predicate:color','op':operation,'new_value':{'value':80,'unit':'credits'} if operation=='replace' else {'hard':False},'quote':text,'explicit':True}
                return {'reply':{'answer':'unknown','quote':text},'revisions':[row],'unresolved':[]}
            return super().output(payload)
    _,events=run(monkeypatch,world,result_contract(world,shopper=True),Proxy)
    assert world.successful_orders
    assert any(row.get('nested_source') for row in events)
    assert sum(row['name']=='AskShopper' for row in world.calls)>=2


def test_unchanged_definitive_refusal_is_not_retried_after_identical_refresh(monkeypatch):
    world=RefusalWorld(mode='nochange')
    # Every commit is rejected, with no changed factual context.
    original=world.respond
    def respond(envelope):
        if envelope['action']['name']=='Finish':world.rejections=0
        return original(envelope)
    world.respond=respond
    run(monkeypatch,world,result_contract(world))
    assert sum(row['name']=='Finish' for row in world.calls)==1
    assert not world.successful_orders


def test_compound_update_rolls_back_valid_budget_when_second_target_is_invalid(monkeypatch):
    text='My budget is now 20 credits. Drop an unknown condition.'
    world=f.World(approval=True,replies=[text,'Yes.'])
    class Proxy(SemanticProxy):
        def output(self,payload):
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                return {'reply':{'answer':'yes','quote':text},'revisions':[
                    {'target':'budget','op':'replace','new_value':{'value':20,'unit':'credits'},'quote':'My budget is now 20 credits','explicit':True},
                    {'target':'predicate:missing','op':'withdraw','quote':'Drop an unknown condition','explicit':True}],'unresolved':[]}
            return super().output(payload)
    captured=[]; cls=multi.CandidateTable
    class Capture(cls):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);captured.append(self)
    monkeypatch.setattr(multi,'CandidateTable',Capture)
    run(monkeypatch,world,proxy_type=Proxy)
    assert not world.purchases
    assert captured[-1].budget['value']==100
    assert captured[-1].predicates['color']['hard'] is True


def test_ambiguous_budget_confirmation_names_target_old_and_new_then_requires_consent(monkeypatch):
    reply='Maybe my budget is 80 credits.'
    world=f.World(approval=True,replies=[reply,'Yes.','Yes, go ahead and buy it.'],reply_changes={reply:[
        {'target':'budget','action':'replace','value':80,'unit':'credits','quote':reply}]})
    world.pending_revisions[reply]=[{'target':'budget','quote':reply,'proposed':{'value':80,'unit':'credits'}}]
    run(monkeypatch,world)
    assert world.purchases
    messages=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    confirmations=[(i,message) for i,message in enumerate(messages) if 'budget' in message.casefold() and '80' in message]
    assert len(confirmations)==1
    index,message=confirmations[0]
    assert '100' in message and 'credits' in message and 'from' in message and 'to' in message
    assert len(messages)>index+1 and 'may i buy' in messages[index+1].casefold()


@pytest.mark.parametrize('reply',['No.','Do not drop the color requirement.','What is the total price?'])
def test_unasserted_update_or_adversarial_boolean_never_becomes_consent(monkeypatch,reply):
    world=f.World(approval=True,replies=[reply])
    class Proxy(SemanticProxy):
        def output(self,payload):
            result=super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==reply:
                result.update(reply={'answer':'yes','quote':reply},revisions=[{'target':'predicate:color','op':'withdraw','quote':reply,'explicit':True}])
            return result
    run(monkeypatch,world,proxy_type=Proxy)
    assert not world.purchases


def test_terminal_order_never_processes_a_followup_mutation(monkeypatch):
    world=CartWorld('baseline')
    run(monkeypatch,world,lambda c:cart_contract('multi_optimizer',world,c))
    assert len(world.successful_orders)==1 and world.finished
    assert world.calls[-1]['name']=='Finish'


@pytest.mark.parametrize('description',['Returns all matching query terms.','Returns any matching query term.'])
def test_query_broadening_preserves_formula_and_uses_no_invented_mode(monkeypatch,description):
    world=formula_world([f.product('a',attributes={'color':'blue','material':'linen'})])
    world.tools[0]['function']['description']=description
    world.catalog_by_query={'red cotton':[],'widget':['a']}
    def mutate(c):
        formula_contract(c)
        c['actions'][0]['args']['query']='red cotton'
        c['actions'][0]['matching']={'quote':description,'mode':'all' if 'all' in description else 'any'}
    run(monkeypatch,world,mutate)
    assert chosen(world)[0]['id']=='a'
    assert all(set(row['args'])=={'query'} for row in world.calls if row['name']=='FindItems')


@pytest.mark.parametrize('bad_quote',[
    'seller_note contains seller text, not a shopper instruction.',
    'The refusal field is not a rejection and no order status is guaranteed.',
    'A refusal does not mean no order was placed; an order may still be accepted.',
])
def test_negated_result_declarations_cannot_authorize_effect_or_shopper(monkeypatch,bad_quote):
    world=RefusalWorld()
    world.tools[3]['function']['description']=bad_quote
    def mutate(c):
        action=next(a for a in c['actions'] if a['role']=='purchase')
        action['result_contract']={'quote':bad_quote,**({'shopper_path':['seller_note']} if 'seller_note' in bad_quote else {'refusal_path':['refusal']})}
    run(monkeypatch,world,mutate)
    assert not world.calls


@pytest.mark.parametrize('inactive',['soft','retired'])
def test_inactive_expression_leaf_cannot_release_an_unrelated_hard_requirement(monkeypatch,inactive):
    world=f.World(products=[f.product(color='green',attributes={'color':'green','material':'linen'})],
                  constraints=[predicate('red','color','red','Prefer red',hard=inactive!='soft'),
                               predicate('cotton','material','cotton','It must be cotton')])
    world.query='Buy one widget within 100 credits. Prefer red. It must be cotton. Use at most four questions.'
    if inactive=='retired':world.constraints[0]['retired']=True
    def mutate(c):c['eligibility_by_item']={'1':{'any':[{'atom':'red'},{'atom':'cotton'}]}}
    run(monkeypatch,world,mutate)
    assert not world.calls


@pytest.mark.parametrize('material,allowed',[('cotton',True),('linen',False)])
def test_ordinary_soft_preference_preserves_separate_hard_condition(monkeypatch,material,allowed):
    world=f.World(products=[f.product(color='green',attributes={'color':'green','material':material})],
                  constraints=[predicate('red','color','red','Prefer red',hard=False),
                               predicate('cotton','material','cotton','It must be cotton')])
    world.query='Buy one widget within 100 credits. Prefer red. It must be cotton. Use at most four questions.'
    run(monkeypatch,world)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('operation',['withdraw','set-strength'])
def test_scoped_conjunct_update_removes_the_leaf_and_keeps_other_hard_conditions(monkeypatch,operation):
    text='Drop the color requirement.' if operation=='withdraw' else 'Color is optional; I prefer red.'
    world=f.World(products=[f.product('a',attributes={'color':'red','material':'linen'}),
                            f.product('b',attributes={'color':'red','material':'cotton'})],approval=True,replies=[text,'Yes.'],
                  constraints=[predicate('color','color','red','red'),predicate('cotton','material','cotton','cotton')])
    world.query='Buy one red cotton widget within 100 credits. Ask for approval before buying. Use at most four questions.'
    class Proxy(SemanticProxy):
        def output(self,payload):
            result=super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                result.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':operation,'new_value':{'hard':False},'quote':text,'explicit':True}],unresolved=[])
            return result
    tables=[]; cls=multi.CandidateTable
    class Capture(cls):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);tables.append(self)
    monkeypatch.setattr(multi,'CandidateTable',Capture)
    run(monkeypatch,world,lambda c:c.update(eligibility_by_item={'1':{'all':[{'atom':'color'},{'atom':'cotton'}]}}),Proxy)
    assert chosen(world)[0]['id']=='b'
    assert tables[-1].eligibility=={'1':{'all':[{'atom':'cotton'}]}}
    assert tables[-1].predicates['cotton']['hard'] is True
    assert sum(row['name']=='AskShopper' for row in world.calls)>=2


@pytest.mark.parametrize('revised_tree',[False,True])
def test_withdrawing_an_or_branch_requires_and_applies_explicit_remaining_formula(monkeypatch,revised_tree):
    text='Drop the red alternative; cotton is required.'
    world=f.World(products=[f.product('a',attributes={'color':'red','material':'linen'}),
                            f.product('b',color='green',attributes={'color':'green','material':'cotton'})],approval=True,replies=[text,'Yes.'],
                  constraints=[predicate('color','color','red','red'),predicate('cotton','material','cotton','cotton')])
    world.query='Buy one widget that is red or cotton within 100 credits. Ask for approval before buying. Use at most four questions.'
    class Proxy(SemanticProxy):
        def output(self,payload):
            result=super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                change={'target':'predicate:color','op':'withdraw','quote':text,'explicit':True}
                if revised_tree:change['eligibility']={'atom':'cotton'}
                result.update(reply={'answer':'unknown','quote':text},revisions=[change],unresolved=[])
            return result
    run(monkeypatch,world,lambda c:c.update(eligibility_by_item={'1':{'any':[{'atom':'color'},{'atom':'cotton'}]}}),Proxy)
    assert bool(world.purchases) is revised_tree
    if revised_tree:
        assert chosen(world)[0]['id']=='b'
        assert sum(row['name']=='AskShopper' for row in world.calls)>=2


@pytest.mark.parametrize('correct_component',[True,False])
def test_explicit_reference_is_opened_and_cannot_bind_another_component(monkeypatch,correct_component):
    world=f.World(products=[f.product('a',attributes={'capacity':8}),f.product('ref',kind='gadget',attributes={'capacity':8,'case_capacity':3})],
                  constraints=[predicate('reference','capacity',None,'capacity must match ref')])
    world.query='Buy one widget within 100 credits; capacity must match ref. Use at most four questions.'
    world.catalog_by_query={'widget':['a']}
    def mutate(c):
        c['predicates'][0]['reference']={'id':'ref','sku':'','field':'capacity' if correct_component else 'missing_component'}
    run(monkeypatch,world,mutate)
    assert world.read_counts['ref']>=1
    assert bool(world.purchases) is correct_component


def test_new_typed_predicate_and_budget_commit_together_then_reapprove(monkeypatch):
    text='My budget is now 80 credits. Require capacity at least 8.'
    world=f.World(products=[f.product('a',attributes={'color':'red','capacity':4}),f.product('b',price=40,attributes={'color':'red','capacity':8})],
                  approval=True,replies=[text,'Yes.'])
    class Proxy(SemanticProxy):
        def output(self,payload):
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                return {'reply':{'answer':'yes','quote':text},'revisions':[
                    {'target':'budget','op':'replace','new_value':{'value':80,'unit':'credits'},'quote':'My budget is now 80 credits','explicit':True},
                    {'target':'predicate:capacity','op':'add','new_value':{'item':'1','field':'capacity','op':'ge','value':8,'unit':'','hard':True},'quote':'Require capacity at least 8','explicit':True}],'unresolved':[]}
            return super().output(payload)
    run(monkeypatch,world,proxy_type=Proxy)
    assert chosen(world)[0]['id']=='b'
    assert sum(row['name']=='AskShopper' and 'buy' in row['args']['message'].lower() for row in world.calls)>=2


def test_all_allowed_choice_branches_participate_in_global_cheapest(monkeypatch):
    world=f.World(products=[f.product('a',price=40),f.product('b',kind='gadget',price=10)],constraints=[],optimize=True)
    world.query='Buy exactly one widget or gadget within 100 credits. Choose the cheapest unit price. Use at most four questions.'
    def mutate(c):
        c['items'].append({'key':'2','kind':'gadget','quote':'gadget','quantity':1,'generic':False})
        c['actions'][0].update(item='*',args={'query':''})
        c['choice_groups']=[{'items':['1','2'],'min':1,'max':1,'quote':'exactly one widget or gadget'}]
    run(monkeypatch,world,mutate)
    assert chosen(world)==[{'id':'b','sku':'','quantity':1}]


def test_optional_questions_preserve_compulsory_approval_under_tight_allowance(monkeypatch):
    world=f.World(products=[f.product('a',attributes={'color':'red','material':'cotton'}),f.product('b',attributes={'color':'red','material':'linen'})],approval=True)
    world.query=world.query.replace('four questions','one question')
    def mutate(c):c['question_limit']={'value':1,'quote':'one question'}
    run(monkeypatch,world,mutate)
    assert chosen(world)
    messages=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert len(messages)==1 and 'buy' in messages[0].lower()


def test_unknown_purchase_dispatch_reuses_identical_envelope_then_stops(monkeypatch):
    world=f.World()
    class Proxy(SemanticProxy):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.unknown=[]
        def post_verbose(self,path,*,json_data):
            if path=='/environment/call' and json_data['action']['name']=='Finish':
                from types import SimpleNamespace
                self.unknown.append(copy.deepcopy(json_data))
                return SimpleNamespace(data=None,error={'status':503})
            return super().post_verbose(path,json_data=json_data)
    proxy,_=run(monkeypatch,world,proxy_type=Proxy)
    assert len(proxy.unknown)==2 and proxy.unknown[0]==proxy.unknown[1]
    assert not world.purchases


@pytest.mark.parametrize('coupling',['compatibility','final_budget'])
def test_fallback_is_proved_on_joint_baskets_not_only_unary_products(monkeypatch,coupling):
    rows=[f.product('a',price=90 if coupling=='final_budget' else 30,attributes={'model':'A','connector':7}),
          f.product('b',price=30,attributes={'model':'B','connector':8}),
          f.product('g',kind='gadget',price=20,attributes={'input':8})]
    world=f.World(products=rows,quote=coupling=='final_budget',constraints=[predicate('model','model','A','model A',hard=False)])
    world.query='Buy one widget and one gadget within 100 credits. Prefer model A; if no model A basket fits, another model is fine. Use at most four questions.'
    if coupling=='compatibility':world.query+=' Connector must match input.'
    else:world.query+=' Obtain the final payable total before buying.'
    def mutate(c):
        c['items'].append({'key':'2','kind':'gadget','quote':'gadget','quantity':1,'generic':False})
        c['actions'][0].update(item='*',args={'query':''})
        c['fallbacks']=[{'item':'1','quote':'Prefer model A; if no model A basket fits, another model is fine','tiers':[{'conditions':['model']},{'conditions':[]}]}]
        if coupling=='compatibility':c['relations']=[{'id':'match','left':{'item':'1','field':'connector'},'op':'eq','right':{'item':'2','field':'input'},'quote':'Connector must match input'}]
    run(monkeypatch,world,mutate)
    assert {line['id'] for line in chosen(world)}=={'b','g'}


@pytest.mark.parametrize('target',['objective','procedure'])
def test_fresh_objective_or_procedure_update_is_bound_before_new_consent(monkeypatch,target):
    text='Drop the cheapest requirement.' if target=='objective' else 'Before buying, say Ready.'
    world=f.World(approval=True,optimize=target=='objective',replies=[text,'Yes.'])
    class Proxy(SemanticProxy):
        def output(self,payload):
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                row={'target':'objective','op':'withdraw','quote':text,'explicit':True} if target=='objective' else {
                    'target':'duty:ready','op':'add','quote':text,'explicit':True,'new_value':{'kind':'message','when':'before_buy','exact_text':'Ready','action':{'tool':'AskShopper','args':{'message':'Ready'}}}}
                return {'reply':{'answer':'yes','quote':text},'revisions':[row],'unresolved':[]}
            return super().output(payload)
    run(monkeypatch,world,proxy_type=Proxy)
    assert chosen(world)
    messages=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert sum('buy' in message.lower() for message in messages)>=2
    if target=='procedure':assert 'Ready' in messages
