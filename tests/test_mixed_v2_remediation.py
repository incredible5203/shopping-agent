"""Scoped Wesley repairs on the current primary source, entirely offline."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import pytest
from test_mixed_round4_remediation import mixed, state, observe, CartWorld, ScriptedProxy
from test_mixed_semantic_update import state as semantic_state
from test_mining_runtime import TOOLS, requirement, approval, record, tool


def test_unique_quote_offsets_inventory_namespace_and_runtime_targets(mixed):
    query='Buy one red item. Use at most 12 steps. Finish.'
    value=state(mixed,query=query)
    value.apply({'coverage_complete':False,'clauses':[{'span':[999,1000],'quote':query,'kind':'hard','targets':['requested-color','steps','finish','stock']}]},1)
    assert value.clauses[0]['span']==[0,len(query)] and not value.clause_unresolved
    value.apply({'request_coverage_complete':False},2)
    assert value.clause_unresolved
    value.apply({'requirements_complete':True},3)
    assert value.clause_unresolved


def test_omitted_tail_and_unsupported_target_explain_real_evidence(mixed):
    query='Buy one red item. Do not select stripes.'
    value=state(mixed,query=query)
    value.apply({'clauses':[{'quote':'Buy one red item.','kind':'hard','targets':['requested-color']}]},1)
    assert not value.clauses and value.ledger_unowned==['Do not select stripes.'] and value.plan['requirements_complete'] is False
    value.apply({'clauses':[{'quote':query,'kind':'hard','targets':['fabricated-rule']}]},1)
    assert not value.clauses and any('model clause ledger not adopted' in note and 'invalid quoted span or target' in note for note in value.advisory_diagnostics)


@pytest.mark.parametrize('reply', ['Yes, please proceed.', 'No problem, but please hurry.', 'No worries, go ahead.', 'No need to ask again, just buy it.'])
def test_whole_ordinary_consent_positive_entrypoint(mixed,monkeypatch,reply):
    class IdiomWorld(CartWorld):
        def respond(self,envelope):
            output=super().respond(envelope)
            if envelope['action']['name']=='AskShopper':self.approved=self.proposal()
            return output
        def compile(self,snapshot):
            result=super().compile(snapshot)
            for row in result.get('completed_procedures',[]):row['quote']=self.reply
            return result
    world=IdiomWorld(reply=reply)
    monkeypatch.setattr(mixed,'ProxyClient',lambda **kwargs:ScriptedProxy(world))
    mixed.run_episode(world.episode(),telemetry=[])
    assert world.finished and world.bought==['a']


@pytest.mark.parametrize('reply',['No need to buy it.','No worries, but confirm the price?','Yes, but not red.','Yes if it costs less.'])
def test_whole_reply_conditions_remain_unknown(mixed,reply):
    assert mixed._reply_polarity(reply) is None


@pytest.mark.parametrize('reply,expected',[('Yes, please change it.',80),('No, keep it at 100.',100),('No, thanks.',100)])
def test_scoped_plain_confirmation_response(mixed,reply,expected):
    value=state(mixed)
    observe(value,record(currency='credits'))
    text='Maybe 80 credits would be better.'
    observe(value,text,'AskShopper',{'message':'Any changes?'},2)
    value.apply({'budget':80,'rule_updates':[{'field':'budget','source_id':'2','quote':text}]},2)
    task=next(row for row in value.work if 'Confirm change:' in row['args'].get('message',''))
    assert 'from 100 to 80' in task['args']['message'] and '{' not in task['args']['message']
    assert value.guard('AskShopper',task['args'],steps_left=12)[0]
    observe(value,reply,'AskShopper',task['args'],3)
    value.apply({'requirements_complete':True},3)
    assert value.plan['budget']==expected and not value.pending_rule_revisions


def test_complete_spending_form_avoids_confirmation_and_respects_unit(mixed):
    value=state(mixed,procedures=[approval()],questions_limit=1)
    text='Actually, I can only spend 80 credits now.'
    observe(value,text,'AskShopper',{'message':'Any changes?'},1)
    value.apply({'budget':80,'rule_updates':[{'field':'budget','source_id':'1','quote':text}]},1)
    assert value.plan['budget']==80 and not value.pending_rule_revisions
    assert not value.revision_questions
    other='Actually, I can only spend 70 dollars now.'
    observe(value,other,'AskShopper',{'message':'Any changes?'},2)
    value.apply({'budget':70,'rule_updates':[{'field':'budget','source_id':'2','quote':other}]},2)
    assert value.plan['budget']==80 and value.pending_rule_revisions


def test_confirmation_reserves_real_approval_and_reasks_only_once(mixed):
    value=state(mixed,procedures=[approval()],questions_limit=2)
    text='Maybe 80 credits would be better.'
    observe(value,text,'AskShopper',{'message':'Any changes?'},1)
    value.apply({'budget':80,'rule_updates':[{'field':'budget','source_id':'1','quote':text}]},1)
    first=next(iter(value.revision_questions));task=next(row for row in value.work if mixed._stable((row['tool_name'],row['args']))==first)
    assert not value.guard(task['tool_name'],task['args'],steps_left=12)[0]
    assert 'last required approval' in value.advisory_diagnostics[-1]
    value.plan['questions_limit']=5
    observe(value,'I am uncertain.','AskShopper',task['args'],2)
    value.apply({'requirements_complete':True},2)
    assert len(value.revision_questions)==2 and len({key for key in value.revision_questions})==2


class LiteralRefusalWorld(CartWorld):
    def __init__(self,literal):super().__init__('purchase_rejection');self.literal=literal
    def respond(self,envelope):
        output=super().respond(envelope)
        if isinstance(output['observation'],dict) and output['observation'].get('error'):
            output['observation']={'error':self.literal};self.responses[-1]=copy.deepcopy(output)
        return output


@pytest.mark.parametrize('literal,recovered',[('No order was placed because the selected item is out of stock.',True),('The receipt failed; an order may have been placed.',False),('This does not mean no order was placed.',False)])
def test_actual_no_effect_sentence_vs_unknown_entrypoint(mixed,monkeypatch,literal,recovered):
    world=LiteralRefusalWorld(literal)
    monkeypatch.setattr(mixed,'ProxyClient',lambda **kwargs:ScriptedProxy(world))
    mixed.run_episode(world.episode(),telemetry=[])
    assert world.failed_orders==['a']
    assert world.bought==(['b'] if recovered else [])
    assert world.finished is recovered


class SingularWorld(CartWorld):
    """A real one-unit mutation and quantity-less cart, not a missing default."""
    def __init__(self):
        super().__init__()
        for entry in self.tools:
            fn=entry['function']
            if fn['name']=='AddToCart':fn['description']='Add a specific variant to the cart.';fn['parameters']['properties'].pop('quantity');fn['parameters']['required'].remove('quantity')
            if fn['name']=='Finish':fn['description']='Purchase a single listing and finish, or decline.';fn['parameters']['properties'].pop('quantity')
    def choose(self):
        name,args=super().choose();args=dict(args)
        if name in {'AddToCart','Finish'}:args.pop('quantity',None)
        return name,args
    def compile(self,snapshot):
        result=super().compile(snapshot)
        for role in result['roles']:
            if role['tool'] in {'AddToCart','Finish'}:role.pop('quantity_path',None)
        if result.get('cart_projection'):result['cart_projection'].pop('quantity_path',None)
        for quote in result.get('cost_quotes',[]):quote.pop('quantity_path',None)
        return result
    def respond(self,envelope):
        request=copy.deepcopy(envelope);name=request['action']['name']
        if name=='AddToCart' or name=='Finish' and request['action']['args'].get('mode')=='buy':request['action']['args']['quantity']=1
        result=super().respond(request)
        self.calls[-1]=copy.deepcopy(envelope['action'])
        if isinstance(result['observation'],dict) and isinstance(result['observation'].get('cart'),list):
            for row in result['observation']['cart']:row.pop('quantity',None)
            self.responses[-1]=copy.deepcopy(result)
        return result


def test_documented_single_unit_add_and_quantityless_cart_entrypoint(mixed,monkeypatch):
    world=SingularWorld()
    monkeypatch.setattr(mixed,'ProxyClient',lambda **kwargs:ScriptedProxy(world))
    mixed.run_episode(world.episode(),telemetry=[])
    assert world.finished and world.bought==['a'],world.calls
    assert all('quantity' not in row['args'] for row in world.calls if row['name'] in {'AddToCart','Finish'})


def test_missing_quantity_without_actual_semantics_is_not_one(mixed):
    value=state(mixed)
    extra=tool('Insert','Add products to the cart.',{'id':{'type':'string'}},['id'])
    value=semantic_state(mixed,tools=[*TOOLS,extra],roles=[{'tool':'ReadItem','role':'detail'},{'tool':'Insert','role':'cart_add','id_path':['id']}])
    observe(value,record(currency='credits'))
    assert not value.guard('Insert',{'id':'a'},steps_left=12)[0]


def test_cartless_cart_phase_is_compile_diagnostic_selection_remains_supported(mixed):
    tools=[row for row in TOOLS if row['function']['name']!='ReadCart']
    value=mixed.LivePlan('Buy one red item. Ask for approval before buying, spend at most 100 credits.',copy.deepcopy(tools),'mixed_adaptive')
    roles=[{'tool':'AskShopper','role':'message','procedure_id':'approval'}]
    from test_mining_runtime import plan
    with pytest.raises(ValueError,match='cart-view capability'):
        value.apply(plan(roles=roles,procedures=[approval(phase='approval')]),0)
    value.apply(plan(roles=roles,procedures=[approval(phase='selection')]),0)
    assert value.procedure_specs['approval']['phase']=='selection'


@pytest.mark.parametrize('raw,quantity,expected', [('in_stock',1,'pass'),('Available now',1,'pass'),('In stock (12 units)',2,'pass'),('Only 2 left',2,'pass'),('yes',2,'unknown')])
def test_grounded_stock_availability_vs_physical_quantity(mixed,raw,quantity,expected):
    value=semantic_state(mixed,requirements=[requirement(),requirement(id='available',field='@stock',value=True,quote='item')],expected_quantities={'1':quantity})
    observe(value,record(currency='credits',price=20,in_stock=raw))
    assessment=value.assess_basket([mixed.CartLine('a','',quantity,'1')],budget=100,unit='credits',expected_quantities={'1':quantity},constraint_assessments=value.constraint_assessments())
    assert assessment.status==expected


@pytest.mark.parametrize('description',['Contact the shopper.','Relay a question to the customer and return their reply.','Talk to the user.','Send a text to the buyer.'])
def test_grounded_message_and_raw_fact_compare_roles(mixed,description):
    tools=[*TOOLS,tool('Relay',description,{'message':{'type':'string'}},['message']),tool('Contrast','Return side-by-side raw product facts.',{'id':{'type':'string'}},['id'])]
    value=semantic_state(mixed,tools=tools)
    value.apply({'roles':[{'tool':'Relay','role':'message'},{'tool':'Contrast','role':'compare'}]},0)
    assert value.guard('Relay',{'message':'What color?'},steps_left=12)[0]
    assert value.guard('Contrast',{'id':'a'},steps_left=12)[0]


def test_long_combined_question_has_actual_shorter_fallback(mixed):
    value=state(mixed,named=True,procedures=[approval()],record_bindings={'price_path':['price'],'stock_path':['in_stock'],'currency_path':['currency']})
    value.tools['AskShopper']['function']['parameters']['properties']['message']['maxLength']=100
    observe(value,record(title='Red widget with '+('a very long observed title '*15),currency='credits'))
    value.apply({'evidence_questions':[{'kind':'membership_approval','id':'a','item':'1','procedure_id':'approval','tool_name':'AskShopper','args':{'message':''},'message_path':['message']}]},1)
    text=value.work[-1]['args']['message']
    assert len(text)<=100 and all(word in text for word in ('a','widget','1','credits','buy'))


def test_independent_hard_clause_not_softened_by_later_preference(mixed):
    value=state(mixed)
    observe(value,record(currency='credits',attributes={'color':'red','technology':'LED','cable':'short'}))
    reply='LED only. I would prefer a long cable too.'
    observe(value,reply,'AskShopper',{'message':'Any technology requirement?'},2)
    value.apply({'requirements':[requirement(id='tech',field='technology',value='LED',source_id='2',quote='LED only.')]},2)
    assert value.requirements['tech']['hard'] is True and 'tech' not in value.pending_revisions
    other=state(mixed)
    observe(other,record(currency='credits',attributes={'color':'red','technology':'LED'}))
    text='If it is cheap, LED only.'
    observe(other,text,'AskShopper',{'message':'Any changes?'},2)
    other.apply({'requirements':[requirement(id='tech',field='technology',value='LED',source_id='2',quote='LED only.')]},2)
    assert 'tech' not in other.requirements and 'tech' in other.pending_revisions


def test_same_context_read_bound_preserves_refresh_after_actual_change(mixed):
    value=state(mixed)
    observe(value,record(currency='credits'),step=1)
    observe(value,record(currency='credits'),step=2)
    assert not value.guard('ReadItem',{'id':'a'},steps_left=12)[0]
    # R18 plan section 4 (X0: remove the repeated page and product rereads): a requirement, procedure, approval or
    # cart revision changes what is wanted from evidence already read, never what the store returns for the same
    # record, so it no longer licenses an identical read. The actual change that must still allow the refresh is a
    # store event (here an unscoped one at step 3); the purchase gate's post-approval refresh is kept separately.
    value.event_floor=3
    assert value.guard('ReadItem',{'id':'a'},steps_left=12)[0]


@pytest.mark.parametrize('operator',['<','>','=','|','&','+','-'])
def test_request_coverage_cannot_omit_meaningful_operator(mixed,operator):
    query='Buy one red item '+operator
    value=state(mixed,query=query)
    value.apply({'clauses':[{'quote':query[:-2],'kind':'hard','targets':['requested-color']}]},1)
    assert not value.clauses and any('model clause ledger not adopted' in note and 'uncovered' in note for note in value.advisory_diagnostics)


from test_mixed_semantic_update import AcceptedUnfinishedWorld
class SeparateFinishWorld(AcceptedUnfinishedWorld):
    def __init__(self):super().__init__();self.tools.append(tool('End','End the session.',{},[]))
    def choose(self):
        if self.bought:return 'End',{}
        return super().choose()
    def compile(self,snapshot):
        result=super().compile(snapshot);result['roles'].append({'tool':'End','role':'finish_only'});return result
    def respond(self,envelope):
        if envelope['action']['name']!='End':return super().respond(envelope)
        assert envelope['step']==len(self.calls)+1
        self.calls.append(copy.deepcopy(envelope['action']));self.finished=True
        result={'observation':{'ended':True},'finished':True};self.responses.append(copy.deepcopy(result));return result


def test_accepted_order_then_declared_nonordering_finish_entrypoint(mixed,monkeypatch):
    world=SeparateFinishWorld();monkeypatch.setattr(mixed,'ProxyClient',lambda **kwargs:ScriptedProxy(world))
    mixed.agent_main(world.episode())
    assert world.finished and world.bought==['a'] and world.calls[-1]=={'name':'End','args':{}}
    assert len([row for row in world.calls if row['name']=='Finish'])==1


@pytest.mark.parametrize('description',['Place an order for one listing.','Purchase a single listing and finish.','Order the listing (one unit)'])
def test_actual_singular_order_description_forms(mixed,description):
    value=state(mixed);value.tools['Finish']['function']['description']=description
    value.tools['Finish']['function']['parameters']['properties'].pop('quantity')
    assert value.single_unit_operation('Finish')
