"""Late R12 whole-suite regressions: source roles remain unresolved until actual proof."""
import copy
import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted
from test_multi_six_remediation import load


def dimension_case(*,raw=20000,unit='mAh',source='at least 10000 mAh',op='ge',approval=False):
    query='Buy one widget within 100 credits. Require '+source+'.'
    if approval:query+=' Ask for my approval before buying.'
    query+=' Use at most 3 questions.'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'dimension','item':'1','field':'capacity','op':op,'value':10000,'unit':'mAh','hard':True,'quote':source}],budget={'value':100,'unit':'credits','quote':'100 credits'},question_limit={'value':3,'quote':'3 questions'})
    if approval:request['duties']=[h.approval_duty('Ask for my approval before buying')]
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',30,capacity=raw);product['units']={'capacity':unit} if unit else {}
    return query,request,product


@pytest.mark.parametrize('raw,unit',[(20000,'mAh'),('20000mAh','')])
@pytest.mark.parametrize('approval',[False,True])
def test_bare_comparison_gets_actual_source_role_and_fact_question_then_fresh_consent(target,raw,unit,approval):
    query,request,product=dimension_case(raw=raw,unit=unit,approval=approval)
    world=h.World([product],query,shopper=lambda q,w:'Yes.')
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==1+approval
    first=world.messages[0]
    assert 'at least 10000 mAh' in first and 'capacity' in first and str(raw) in first
    assert 'money' in first.lower() or 'monetary' in first.lower()
    assert 'permission to order' in first.lower()
    if approval:assert 'may i buy' in world.messages[-1].lower()


@pytest.mark.parametrize('adverse',['no','false_relation','wrong_unit','financial_head','foreign_sibling','same_unit_sibling','outer_no','outer_refusal','outer_reject','conditional','comma_scope','numeric_prefix','multiitem','changed_field','not','or','optional'])
def test_bare_dimension_staging_cannot_clear_false_wrong_scope_or_independent_money(target,adverse):
    query,request,product=dimension_case()
    if adverse=='false_relation':product['facts']['capacity']=9000
    if adverse=='wrong_unit':product['units']={'capacity':'OTHER'}
    if adverse=='financial_head':query=query.replace('Require at least','Total must be at least')
    if adverse=='outer_no':query=query.replace('Require at least','No products at least')
    if adverse=='outer_refusal':query=query.replace('Require at least',"I don't want anything at least")
    if adverse=='outer_reject':query=query.replace('Require at least','I reject anything at least')
    if adverse=='conditional':query=query.replace('Require at least','Only if I later agree, at least')
    if adverse=='comma_scope':query=query.replace('Require at least',"I don't want anything, at least")
    if adverse=='numeric_prefix':query=query.replace('Require at least','At most 10 TOKENS and at least')
    if adverse in ('foreign_sibling','same_unit_sibling'):query+=' Total must be under 10 '+('TOKENS' if adverse=='foreign_sibling' else 'credits')+'.'
    if adverse=='not':request['eligibility_by_item']={'1':{'not':{'atom':'dimension'}}}
    if adverse=='or':
        query+=' Red is an alternative.'
        request['predicates'].append({'key':'red','item':'1','field':'color','op':'eq','value':'red','unit':'','hard':True,'quote':'Red'})
        request['eligibility_by_item']={'1':{'any':[{'atom':'dimension'},{'atom':'red'}]}}
    if adverse=='multiitem':
        request['items'].append(h.item('2','gadget'));query+=' Buy one gadget.'
    if adverse=='optional':request['choice_groups']=[{'key':'optional','items':['1'],'min':0,'max':1,'quote':'widget'}]
    def shopper(question,world):
        if adverse=='changed_field':world.products[0]['facts']['capacity']=9000
        return 'No.' if adverse=='no' else 'Yes.'
    world=h.World([product],query,shopper=shopper)
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v,'no' if adverse=='no' else 'yes'))
    assert not world.purchases
    if adverse in ('financial_head','foreign_sibling','same_unit_sibling','outer_no','outer_refusal','outer_reject','conditional','comma_scope','numeric_prefix','multiitem','not','or','optional'):assert not world.calls


@pytest.mark.parametrize('name',['agent.py','alternate.py'])
@pytest.mark.parametrize('phrase,allowed',[('Use at most 3 questions',True),('Use no more than 3 questions',True),('Use at least 3 questions',False),('Use exactly 3 questions',False),('Do not use at most 3 questions',False)])
def test_short_maximum_quote_needs_actual_upper_direction_not_merely_satisfied_interval(name,phrase,allowed):
    module=load(name);source='Buy one widget. '+phrase+'.'
    plan={'items':[],'predicates':[],'question_limit':{'value':3,'quote':'3 questions'}}
    coverage=getattr(module,'verify_money_coverage',None) or module.price_interval_coverage
    if allowed:assert coverage([],source,plan)=={}
    else:
        with pytest.raises(ValueError):coverage([],source,plan)


@pytest.mark.parametrize('name',['agent.py','alternate.py'])
@pytest.mark.parametrize('tail,allowed',[('A voucher above 20 credits',True),('A voucher above 20 credits; Total must be under 10 TOKENS',False)])
def test_local_voucher_threshold_role_does_not_own_an_independent_financial_sibling(name,tail,allowed):
    module=load(name);source='Buy one widget within 100 credits. '+tail+'.'
    plan={'items':[],'predicates':[],'budget':{'value':100,'unit':'credits','quote':'100 credits'}}
    coverage=getattr(module,'verify_money_coverage',None) or module.price_interval_coverage
    if allowed:assert coverage([],source,plan)=={}
    else:
        with pytest.raises(ValueError):coverage([],source,plan)
