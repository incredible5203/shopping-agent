"""Prospective R14 MULTI acceptance, frozen before implementation edits.

Offline native entrypoints and scripted extraction isolate controller contracts.
These visible development cases are not a held-out race/model evaluation.
"""
import copy
import json

import pytest

from test_multi_r11_remediation import target, run_selection
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY


@pytest.mark.parametrize('first',[
    'Saffron that one please.', 'Saffron - that one.',
    'Saffron | that one.', 'Saffron (that one).',
    'Porcelain => that one.', 'Striped + that one.',
])
@pytest.mark.parametrize('label',['whole','split'])
@pytest.mark.parametrize('withdraw',[False,True])
def test_source_argument_survives_separator_and_same_call_act(target,first,label,withdraw):
    world,result=run_selection(target,first,label=label,withdraw=withdraw)
    assert bool(world.purchases) is withdraw
    if withdraw:
        assert len(world.messages)==3
        assert 'withdraw' in world.messages[1].casefold()
        assert world.messages[-1].startswith('May I buy')
    else:
        # A registered meaning Yes is insufficient property/withdrawal authority.
        assert not any(e.get('purchase_authority') for e in result.events
                       if e.get('event') in ('source_arguments_withdrawn','selection_cells_withdrawn'))


@pytest.mark.parametrize('reply',['Yes.','That one, yes. Please order.'])
def test_closed_current_deictic_approval_is_not_a_new_property(target,reply):
    world,_=run_selection(target,reply)
    assert world.purchases and len(world.messages)==1


@pytest.mark.parametrize('mode',['omitted','false_price','truthful'])
@pytest.mark.parametrize('exhaustive',[False,True])
def test_nonmoney_total_objective_never_becomes_cheapest(target,mode,exhaustive):
    quote='the lowest total weight'
    objective={'mode':'lexicographic','scope':'item','criteria':[{'field':'weight' if mode=='truthful' else '@payable_total','direction':'min'}],'quote':quote}
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},
                       objective=None if mode=='omitted' else objective,exhaustive=exhaustive)
    world=h.World([h.product('a','Widget A',40,weight=1,category='widget'),h.product('b','Widget B',30,weight=5,category='widget')],
                  'Buy one widget with the lowest total weight. Budget 100 credits.',exhaustive=exhaustive)
    execute(target,world,request)
    assert not world.purchases or world.purchases==[{'product_id':'a','quantity':1}]
    if mode=='truthful' and exhaustive:assert world.purchases
    if not exhaustive:assert not world.purchases


def test_truthful_monetary_total_objective_still_selects_cheaper(target):
    quote='the lowest total price'
    objective={'mode':'lexicographic','scope':'item','criteria':[{'field':'@payable_total','direction':'min'}],'quote':quote}
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},objective=objective,exhaustive=True)
    world=h.World([h.product('a','Widget A',40,weight=1,category='widget'),h.product('b','Widget B',30,weight=5,category='widget')],
                  'Buy one widget with the lowest total price. Budget 100 credits.',exhaustive=True)
    execute(target,world,request)
    assert world.purchases==[{'product_id':'b','quantity':1}]


@pytest.mark.parametrize('source',[
    'for under 500 PHP total', 'for a combined total below 500 PHP',
    'with the total cost below 500 PHP', 'spending less than 500 PHP altogether',
])
@pytest.mark.parametrize('expensive',[False,True])
def test_complete_basket_upper_owns_basis_without_erasing_actual_total(target,source,expensive):
    request=h.contract(items=[h.item('1','widget'),h.item('2','cable')],budget={'value':500,'unit':'PHP','quote':source,'strict':True},lines_buy=True)
    products=[h.product('a','Widget A',450 if expensive else 300,currency='PHP',category='widget'),
              h.product('c','Cable C',100,currency='PHP',category='cable')]
    world=h.World(products,'Buy one widget and one cable '+source+'.',tools=h.plain_tools(lines_buy=True))
    execute(target,world,request)
    assert bool(world.purchases) is (not expensive)
    if world.purchases:assert {line['product_id'] for p in world.purchases for line in p['lines']}=={'a','c'}


def monetary_retry(request,source):
    def retry(index,payload,proxy):
        if proxy.purpose(payload)!='compile':return NotImplemented
        fixed=copy.deepcopy(request);fixed['money_uncertainty']={'quote':source}
        return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(fixed)}}],'usage':{'cost':0.001}}
    return retry


@pytest.mark.parametrize('answer,allowed',[
    ('Under 500 PHP.',True),('Less than 500 PHP.',True),
    ('At most 500 PHP.',True),('Under 500 TOKENS.',False),
    ('Under 500 PHP. Include a cable.',False),('Yes.',False),
])
def test_natural_registered_money_answer_preserves_strictness_unit_and_duties(target,answer,allowed):
    source='around 500 PHP'
    request=compiled();request['budget']={'value':500,'unit':'PHP','quote':source,'strict':True}
    request['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',300,currency='PHP')],
                  QUERY.replace('within 100 credits',source),
                  shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else answer)
    execute(target,world,request,reject=monetary_retry(request,source),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases) is allowed
    if allowed:
        assert world.messages[-1].startswith('May I buy')
        assert len(world.messages)<=3


@pytest.mark.parametrize('price',[499,500])
def test_known_strict_bound_cannot_be_widened_by_decoded_inclusive_flag(target,price):
    request=h.contract(items=[h.item('1','widget')],budget={'value':500,'unit':'PHP','quote':'under 500 PHP','strict':False})
    world=h.World([h.product('a','Widget A',price,currency='PHP')],'Buy one widget under 500 PHP.')
    execute(target,world,request)
    assert bool(world.purchases) is (price<500)


@pytest.mark.parametrize('source',['not below 500 PHP','at least 500 PHP','not 500 PHP or below'])
def test_lower_source_cannot_borrow_upper_answer_authority(target,source):
    request=h.contract(items=[h.item('1','widget')],budget={'value':500,'unit':'PHP','quote':source})
    world=h.World([h.product('a','Widget A',300,currency='PHP')],'Buy one widget '+source+'.',shopper=lambda q,w:'At most 500 PHP.')
    execute(target,world,request,reject=monetary_retry(request,source))
    assert not world.purchases


@pytest.mark.parametrize('description',[
    'Search the catalog. Order of results follows relevance.',
    'Search the catalog. Matching products are returned in title order.',
    'Search the catalog and return matching products. Result order is stable.',
])
def test_result_order_noun_does_not_create_terminal_effect(target,description):
    tools=h.plain_tools();tools[0]['function']['description']=description
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',30)],'Buy one widget within 100 credits.',tools=tools)
    execute(target,world,request)
    assert world.purchases


@pytest.mark.parametrize('description',[
    'Search the catalog and purchase the first matching product.',
    'Search the catalog, then place an order for the first result.',
])
def test_composite_terminal_effect_cannot_inherit_read_permission(target,description):
    tools=h.plain_tools();tools[0]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled())
    assert not world.calls and not world.purchases


@pytest.mark.parametrize('description',[
    'Deliver a question to the shopper and return their answer.',
    'This interface sends a message to the shopper about the proposed order.',
    'Use this tool to contact the shopper with the supplied question.',
])
def test_actual_message_effect_can_obtain_current_approval(target,description):
    tools=h.plain_tools();tools[2]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==1


@pytest.mark.parametrize('description',['Read stored questions from the shopper.','List messages mentioning a shopper order.'])
def test_message_role_label_cannot_turn_reads_into_permission(target,description):
    tools=h.plain_tools();tools[2]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled())
    assert not world.purchases and not world.messages


CLAIMS={'type':'object','properties':{'summary':{'type':'string'},'claims':{'type':'array','items':{'type':'object','properties':{
    'field':{'type':'string','description':'One of category, price, in_stock, brand.'},
    'value':{'type':'string'},'evidence':{'type':'string'}},'required':['field','value']}}}}


@pytest.mark.parametrize('source',['Briefly explain why it fits.','Include a short justification.','Give a reason.','Tell me the reason.'])
def test_explicit_explanation_and_declared_claim_duty_require_grounded_nonempty_claims(target,source):
    tools=h.plain_tools();buy=next(t for t in tools if t['function']['name']=='buy')
    buy['function']['description']='Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'
    buy['function']['parameters']['properties']['justification']=copy.deepcopy(CLAIMS)
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',30,options='red')],'Buy one widget within 100 credits. '+source,tools=tools)
    execute(target,world,request)
    assert world.purchases
    justification=next(c['args']['justification'] for c in world.calls if c['name']=='buy')
    assert justification['claims']
    assert any(c['field'] in {'category','price','in_stock'} for c in justification['claims'])


@pytest.mark.parametrize('source',["For some reason my last widget broke.",'No need to explain.'])
def test_incidental_reason_word_does_not_create_explanation_duty(target,source):
    tools=h.plain_tools();next(t for t in tools if t['function']['name']=='buy')['function']['parameters']['properties']['justification']=copy.deepcopy(CLAIMS)
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',30)],'Buy one widget within 100 credits. '+source,tools=tools)
    execute(target,world,request)
    assert world.purchases
    assert 'justification' not in next(c['args'] for c in world.calls if c['name']=='buy')
