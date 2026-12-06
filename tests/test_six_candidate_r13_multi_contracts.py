"""Prospective R13 MULTI contracts, authored before implementation changes.

These independent development fixtures are not claims of implementer-held-out data.
"""
import copy
import json
from pathlib import Path
import pytest
from test_multi_r11_remediation import target, run_selection
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY

FLOORS=[
    'I will reject any offer priced below 70 TOK',
    'Anything costing less than 70 TOK is forbidden',
    'No offer cheaper than 70 TOK is acceptable',
    'It must never cost less than 70 TOK',
    'The price must not fall below 70 TOK',
    'Not one coin under 70 TOK',
]

@pytest.mark.parametrize('source',FLOORS)
def test_complete_outer_denial_cannot_be_a_false_cap(target,source):
    request=h.contract(items=[h.item('1','widget')],budget={'value':70,'unit':'TOK','quote':source,'strict':True})
    world=h.World([h.product('a','Widget A',40,currency='TOK')],'Buy one widget. '+source+'.')
    execute(target,world,request)
    assert not world.purchases

@pytest.mark.parametrize('source',FLOORS)
@pytest.mark.parametrize('price',[40,70,80])
def test_faithful_native_floor_preserves_actual_price_boundary(target,source,price):
    request=h.contract(items=[h.item('1','widget')])
    request['money_bounds']=[{'scope':'basket','basis':'basket_payable','unit':'TOK','quote':source,'lower':{'value':'70','strict':False}}]
    world=h.World([h.product('a','Widget A',price,currency='TOK')],'Buy one widget. '+source+'.')
    execute(target,world,request)
    assert bool(world.purchases)==(price>=70)

@pytest.mark.parametrize('source',['Anything costing more than 70 TOK is forbidden','No offer dearer than 70 TOK is acceptable','The price must not rise above 70 TOK'])
@pytest.mark.parametrize('price',[40,70,80])
def test_dual_upper_denial_does_not_invert_the_other_direction(target,source,price):
    request=h.contract(items=[h.item('1','widget')],budget={'value':70,'unit':'TOK','quote':source})
    world=h.World([h.product('a','Widget A',price,currency='TOK')],'Buy one widget. '+source+'.')
    execute(target,world,request)
    assert bool(world.purchases)==(price<=70)

@pytest.mark.parametrize('first',['Cobalt: this one.','Ceramic… that one.','Linen, carry on with that one.','Oak, run with that one.'])
@pytest.mark.parametrize('label',['whole','split','neutral','omitted'])
def test_independent_selection_span_survives_any_same_call_label(target,first,label):
    world,_=run_selection(target,first,label=label)
    assert not world.purchases
    yes,_=run_selection(target,first,label=label,withdraw=True)
    assert yes.purchases and len(yes.messages)==3
    assert 'withdraw' in yes.messages[1].casefold() and yes.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('field,source,value,unit,op,actual',[
    ('duration','with at least 12 hours duration',12,'hours','ge',24),
    ('duration','with a duration of at least 12 hours',12,'hours','ge',24),
    ('storage','with at least 16GiB of storage',16,'GiB','ge',32),
    ('mass','with a mass of under 2 kg',2,'kg','lt',1.5),
])
@pytest.mark.parametrize('approval',[False,True])
def test_proved_named_dimension_needs_no_source_ownership_question(target,field,source,value,unit,op,actual,approval):
    query='Buy one widget within 100 credits '+source+'. Use at most '+('1' if approval else '0')+' questions.'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'dimension','item':'1','field':field,'op':op,'value':value,'unit':unit,'hard':True,'quote':source}],budget={'value':100,'unit':'credits','quote':'100 credits'},question_limit={'value':int(approval),'quote':('1' if approval else '0')+' questions'})
    if approval:
        query+=' Ask for my approval before buying.';request['duties']=[h.approval_duty('Ask for my approval before buying')]
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',30,**{field:actual});product['units']={field:unit}
    world=h.World([product],query,shopper=lambda q,w:'Yes.')
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==int(approval)

@pytest.mark.parametrize('adverse',['unit','direction','financial_sibling','other_field'])
def test_named_dimension_binding_cannot_hide_false_or_unowned_evidence(target,adverse):
    source='with at least 12 hours duration'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'dimension','item':'1','field':'weight' if adverse=='other_field' else 'duration','op':'le' if adverse=='direction' else 'ge','value':12,'unit':'hours','hard':True,'quote':source}],budget={'value':100,'unit':'credits','quote':'100 credits'})
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',30,duration=24,weight=24);product['units']={'duration':'OTHER' if adverse=='unit' else 'hours','weight':'hours'}
    query='Buy one widget within 100 credits '+source+'.'
    if adverse=='financial_sibling':query+=' Total must be under 5 TOK.'
    world=h.World([product],query,shopper=lambda q,w:'Yes.')
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v))
    assert not world.purchases

@pytest.mark.parametrize('shape',[{'type':'string'},{'type':'object','properties':{'summary':{'type':'string'}},'required':['summary']},{'type':'object','properties':{'claims':{'type':'array','items':{'type':'object','properties':{'field':{'type':'string'},'value':{'type':'string'},'quote':{'type':'string'}},'required':['field','value','quote']}}},'required':['claims']}])
@pytest.mark.parametrize('explicit',[False,True])
def test_source_explanation_duty_and_actual_justification_schema_are_distinct(target,shape,explicit):
    tools=h.plain_tools();buy=next(t for t in tools if t['function']['name']=='buy');buy['function']['parameters']['properties']['justification']=copy.deepcopy(shape)
    query='Buy one widget within 100 credits. '+('Please explain why this choice fits.' if explicit else 'For some reason my previous widget stopped working.')
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',30,colour='red')],query,tools=tools)
    execute(target,world,request)
    assert world.purchases
    order=next(c['args'] for c in world.calls if c['name']=='buy')
    if explicit:assert order.get('justification')
    else:assert 'justification' not in order

@pytest.mark.parametrize('description',['This interface sends a message to the shopper.','The agent may message the shopper using this tool.','You can use this to ask the shopper a question.'])
def test_message_effect_requires_actual_declared_recipient_and_send_act(target,description):
    tools=h.plain_tools();tools[2]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==1

@pytest.mark.parametrize('description',['Read stored messages from the shopper.','List product names that mention a shopper.'])
def test_read_description_is_not_permission_to_satisfy_an_approval_duty(target,description):
    tools=h.plain_tools();tools[2]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert not world.purchases and not world.messages

@pytest.mark.parametrize('first',['Azure, get this one.','Amazing, order that one.'])
def test_compact_actual_withdrawal_is_registered_and_not_purchase_permission(target,first):
    tools=h.plain_tools();tools[2]['function']['parameters']['properties']['content']['maxLength']=200
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==3
    assert len(world.messages[1])<=200 and 'withdraw' in world.messages[1].casefold()
    assert world.messages[-1].startswith('May I buy')
