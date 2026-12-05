"""Finite source-basis, declared-result and repeated-work R12 controls."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY

@pytest.mark.parametrize('basis',['unit_price','line_payable','basket_payable'])
def test_quantity_cannot_turn_a_unit_floor_into_a_line_floor(target,basis):
    source='each widget must cost at least 500 PHP'
    c=h.contract(items=[h.item('1','widget',quote='widget must cost at least 500 PHP',quantity=2)])
    c['money_bounds']=[{'scope':'basket' if basis=='basket_payable' else 'item','item':'1','basis':basis,'unit':'PHP','quote':source,'lower':{'value':'500','strict':False}}]
    # Full item quote owns the complete quantifier rather than a substring.
    c['items'][0]['quote']=source
    w=h.World([h.product('a','Widget A',300,currency='PHP')],'Buy two widgets. '+source+'.')
    execute(target,w,c)
    assert not w.purchases

@pytest.mark.parametrize('shape',['shared_kind','omitted_negation','omitted_sibling'])
def test_interval_source_cannot_drop_referent_or_comparison_scope(target,shape):
    source='at least 500 PHP'
    items=[h.item('1','widget',quote='widget '+source)]
    query='Buy one widget '+source+'.'
    row={'scope':'item','item':'1','unit':'PHP','quote':source,'lower':{'value':'500','strict':False}}
    if shape=='shared_kind':
        items.append(h.item('2','widget',quote='widget '+source));query='Buy one widget '+source+' and one widget '+source+'.'
    if shape=='omitted_negation':
        row={'scope':'basket','unit':'PHP','quote':'under 500 PHP','upper':{'value':'500','strict':True}};query='Buy one widget. Nothing under 500 PHP.'
    if shape=='omitted_sibling':query+=' Total must be under 700 PHP.'
    c=h.contract(items=items);c['money_bounds']=[row]
    w=h.World([h.product('a','Widget A',300,currency='PHP')],query)
    execute(target,w,c)
    assert not w.purchases

@pytest.mark.parametrize('good',[False,True])
def test_typed_no_execution_is_separate_from_arbitrary_business_error(target,good):
    declaration='When error_code is invalid_arguments the call is not executed and no purchase was placed.'
    tools=h.plain_tools();tools[3]['function']['description']+=' '+declaration
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    action=next(a for a in c['actions'] if a['role']=='purchase')
    if good:action['result_contract']={'quote':declaration,'nonexecution':{'quote':declaration,'path':['error_code'],'codes':['invalid_arguments']}}
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],'Buy one widget within 100 credits.',tools=tools)
    def call(world,name,args):
        if name=='buy' and args.get('product_id')=='a':
            world.products[0]['in_stock']=False
            return {'error':'The order failed.','error_code':'invalid_arguments'}
    w.on_call=call;execute(target,w,c)
    assert len(w.purchases)==(2 if good else 1)
    assert w.finished is good
    if good:assert w.purchases[-1]['product_id']=='b'

@pytest.mark.parametrize('error',[None,'Please choose a blue one.'])
def test_ack_metadata_cannot_conceal_error_or_new_instruction(target,error):
    w=h.World([h.product('a','Widget A',30)],QUERY)
    def on_call(world,name,args):
        if name=='message':
            world.messages.append(args['content']);world.replies.append('Yes.')
            return {'reply':'Yes.','sent':True,'error':error}
    w.on_call=on_call
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(w.purchases)==(error is None)


def test_native_question_is_compact_without_internal_rule_ledger(target):
    first='Aqua — that one, please.'
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert w.purchases and len(w.messages)==3
    assert len(w.messages[1])<=300 and first in w.messages[1]
    assert 'predicates' not in w.messages[1] and 'rules' not in w.messages[1]


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

@pytest.mark.parametrize('cooperative',[False,True])
def test_m1_native_variant_route_debt_has_bounded_cart_work_and_real_repair(target,cooperative,tmp_path):
    if target.name not in ('alternate.py','agent_v1.py'):
        world=h.World([h.product('a','Widget A',30 if cooperative else None)],'Buy one widget within 100 credits.')
        request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
        execute(target,world,request)
        assert bool(world.purchases) is cooperative
        assert not any(c['name']=='inspect_cart' for c in world.calls)
        assert len(world.calls)<10
        return
    root=Path(__file__).resolve().parents[1];base=root/'notes/review-evidence/kevin-probes/r11-7a65782/M1'
    harness=module('r12_native_tf_harness',base/'harness.py');fixture=module('r12_native_tf_contract',base/'tf6_contract.py')
    c=fixture.tf6_contract();truth=copy.deepcopy(c);c['actions'][1]['records']['variants']['price']=['current_price']
    def brain(purpose,ctx,req):
        if purpose=='compile':return copy.deepcopy(c)
        if purpose=='relate':
            out=harness.ideal_relate(ctx);request=ctx.get('record_binding_request')
            if request and cooperative:
                rec=copy.deepcopy(request['records']);actual=next(a for a in truth['actions'] if a['role']==request['role'])['records']
                for route in request['missing']:
                    if route[0]=='variants':rec['variants'][route[-1]]=copy.deepcopy(actual['variants'][route[-1]])
                    else:rec[route[-1]]=copy.deepcopy(actual[route[-1]])
                out['record_binding']={'source':ctx['source'],'tool':request['tool'],'role':request['role'],'records':rec}
            return out
        raw=ctx.get('reply');text=raw.get('reply') if isinstance(raw,dict) else raw
        if ctx.get('kind')=='preference':return {'reply':{'answer':'unknown','quote':text},'clarification':{'status':'no_preference','quote':text},'revisions':[],'unresolved':[]}
        return {'reply':{'answer':'yes','quote':text},'revisions':[],'unresolved':[],'clauses':[]}
    def run(path):
        world=harness.TFWorld(harness.policy('TF6-recovery-200000.json'),copy.deepcopy(fixture.TF6_PRODUCTS),replies=['No preference.']*4)
        proxy,events,history=harness.run(h.load(path),world,brain)
        return world,events
    current,events=run(target)
    if cooperative:assert current.finished and len(current.calls)<=12
    else:
        raw=subprocess.check_output(['git','show','690fe2a:implementations/multi_optimizer/alternate.py'],cwd=root)
        old=tmp_path/'alternate.py';old.write_bytes(raw);control,_=run(old)
        assert not current.orders and not control.orders
        assert sum(c['name']=='inspect_cart' for c in control.calls)>=20
        assert sum(c['name']=='inspect_cart' for c in current.calls)<=5
        assert len(current.calls)<len(control.calls)

@pytest.mark.parametrize('bad_transition',[False,True])
def test_fallback_transition_cannot_skip_a_source_ordered_intermediate(target,bad_transition):
    trigger='If the selected offer becomes unavailable, use the next tier instead.'
    q='Buy one widget. Prefer red over blue over yellow. '+trigger+' Ask for my approval before buying.'
    rules=[{'key':colour,'item':'1','field':'colour','op':'eq','value':colour,'unit':'','hard':True,'quote':colour} for colour in ['red','blue','yellow']]
    c=h.contract(items=[h.item('1','widget')],predicates=rules,duties=[h.approval_duty('Ask for my approval before buying')])
    c['fallbacks']=[{'item':'1','quote':'Prefer red over blue over yellow','tiers':[{'conditions':['red']},{'conditions':['blue']},{'conditions':['yellow']}],
        'trigger':{'kind':'selected_offer_loss','quote':trigger,'from_tier':0,'to_tier':2 if bad_transition else 1}}]
    def shopper(q,w):
        if len(w.messages)==1:w.products[0]['in_stock']=False
        return 'Yes.'
    w=h.World([h.product('a','Widget A',30,colour='red'),h.product('b','Widget B',40,colour='blue'),h.product('c','Widget C',50,colour='yellow')],q,shopper=shopper)
    execute(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v))
    assert w.purchases==([] if bad_transition else [{'product_id':'b','quantity':1}])

@pytest.mark.parametrize('denial',['Do not use the next tier.','Never buy the alternative.'])
def test_negative_fallback_object_cannot_be_a_loss_permission(target,denial):
    target_module=h.load(target)
    check=getattr(target_module,'selected_loss_declaration',None) or target_module.offer_loss_source
    quote='If the selected offer becomes unavailable, '+denial
    assert not check({'kind':'selected_offer_loss','quote':quote,'from_tier':0,'to_tier':1},quote)

@pytest.mark.parametrize('shape',[None,[],{},['malformed']])
@pytest.mark.parametrize('reasoning',[0,1])
def test_nonexecutable_choice_view_retains_policy_and_healthy_repair(target,shape,reasoning):
    def reject(n,p,proxy):
        if n!=1:return NotImplemented
        return {'model':p['model'],'choices':shape,'usage':{'reasoning_tokens':reasoning,'cost':0.001}}
    world=h.World([h.product('a','Widget A',30)],QUERY)
    result=execute(target,world,compiled(),reject=reject,env={'ORO_MINER_MODEL_PIN':'anthropic/claude-haiku-5.5'})
    assert bool(world.purchases) is (not reasoning)
    if reasoning:assert len(result.proxy.requests)==1
    assert all(p['model']=='anthropic/claude-haiku-5.5' for p in result.proxy.requests)

@pytest.mark.parametrize('status',['length','content_filter','error'])
def test_inherited_bad_choice_status_is_preserved_and_never_executable(target,status):
    def reject(n,p,proxy):
        return {'model':p['model'],'choices':[{'finish_reason':status,'message':{'content':'{}'}}],'usage':{'reasoning_tokens':1,'cost':0.001}}
    world=h.World([h.product('a','Widget A',30)],QUERY)
    result=execute(target,world,compiled(),reject=reject,env={'ORO_MINER_MODEL_PIN':'anthropic/claude-haiku-5.5'})
    assert not world.purchases and not world.calls and len(result.proxy.requests)<=2

@pytest.mark.parametrize('first',['That one, yes. Please order.','This one, yes. Please get it.'])
def test_actual_closed_deictic_permission_completes_without_hypothetical_tail(target,first):
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Include a cable.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and world.replies==[first] and len(world.messages)==1

@pytest.mark.parametrize('tail',['','. Include a cable.'])
def test_actual_punctuation_spanning_withdrawal_answer_keeps_delivered_sibling(target,tail):
    first='Teal — that one, yes. Please order.'
    def shopper(q,w):
        if len(w.messages)==1:return first
        if not q.startswith('May I buy'):return 'Please drop "'+first+'"'+tail
        return 'Yes.'
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert len(world.messages)>=2 and 'withdraw' in world.messages[1].lower()
    assert 'Please drop "'+first+'"'+tail in world.replies
    assert bool(world.purchases) is (not tail)
    if world.purchases:assert len(world.messages)==3 and world.messages[-1].startswith('May I buy')


def test_unknown_usage_on_malformed_choice_is_accounted_without_specialist_escalation(target):
    def reject(n,p,proxy):
        if n==1:return {'model':p['model'],'choices':[]}
        return NotImplemented
    world=h.World([h.product('a','Widget A',30)],QUERY)
    result=execute(target,world,compiled(),reject=reject)
    assert world.purchases
    assert not any(p['model']==h.SONNET for p in result.proxy.requests)


def test_prefix_literal_unit_sibling_is_not_omitted_from_interval_coverage(target):
    quote='at least PHP 500';query='Buy one widget. '+quote+'. Total must be under PHP 700.'
    request=h.contract(items=[h.item('1','widget')])
    request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':quote,'lower':{'value':'500','strict':False}}]
    world=h.World([h.product('a','Widget A',800,currency='PHP')],query)
    execute(target,world,request)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('currency',['TOKENS','USD'])
def test_native_bound_coverage_keeps_foreign_financial_sibling(target,currency):
    quote='At least 500 PHP';query='Buy one widget. '+quote+'. Total must be under 10 '+currency+'.'
    request=h.contract(items=[h.item('1','widget')]);request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':quote,'lower':{'value':'500','strict':False}}]
    world=h.World([h.product('a','Widget A',600,currency='PHP')],query)
    execute(target,world,request)
    assert not world.purchases and not world.calls


def test_owned_nonmoney_quantity_is_not_a_foreign_financial_operand(target):
    floor='At least 500 PHP';weight='Total weight must be under 10 TOKENS'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'weight','item':'1','field':'weight','op':'lt','value':10,'unit':'TOKENS','hard':True,'quote':weight}])
    request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':floor,'lower':{'value':'500','strict':False}}]
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',600,currency='PHP',weight=8);product['units']={'weight':'TOKENS'}
    world=h.World([product],'Buy one widget. '+floor+'. '+weight+'.')
    execute(target,world,request)
    assert world.purchases==[{'product_id':'a','quantity':1}]

@pytest.mark.parametrize('price',[600,800])
def test_all_owned_native_money_operands_preserve_joint_interval(target,price):
    lower='At least 500 PHP';upper='Total must be under 700 PHP'
    request=h.contract(items=[h.item('1','widget')]);request['money_bounds']=[
        {'scope':'basket','unit':'PHP','quote':lower,'lower':{'value':'500','strict':False}},
        {'scope':'basket','unit':'PHP','quote':upper,'upper':{'value':'700','strict':True}}]
    world=h.World([h.product('a','Widget A',price,currency='PHP')],'Buy one widget. '+lower+'. '+upper+'.')
    execute(target,world,request)
    assert bool(world.purchases)==(price==600)

@pytest.mark.parametrize('sibling',[
    'at most 10 TOKENS','under TOKENS 10','at most 10USD',
    'between 5 and 10 TOKENS','from TOKENS 5 to TOKENS 10',
    'nothing under 10 TOKENS'])
def test_headless_foreign_comparison_cannot_disappear_beside_native_money_floor(target,sibling):
    floor='At least 500 PHP';query='Buy one widget. '+floor+'; '+sibling+'.'
    request=h.contract(items=[h.item('1','widget')]);request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':floor,'lower':{'value':'500','strict':False}}]
    world=h.World([h.product('a','Widget A',600,currency='PHP')],query)
    execute(target,world,request)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('unit',['PHP','TOKENS'])
@pytest.mark.parametrize('field',['weight','capacity'])
def test_named_dimension_comparison_has_truthful_native_predicate_owner(target,unit,field):
    floor='At least 500 PHP';dimension=field+' must be at most 10 '+unit
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'dimension','item':'1','field':field,'op':'le','value':10,'unit':unit,'hard':True,'quote':dimension}])
    request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':floor,'lower':{'value':'500','strict':False}}]
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',600,currency='PHP',**{field:8});product['units']={field:unit}
    world=h.World([product],'Buy one widget. '+floor+'; '+dimension+'.')
    execute(target,world,request)
    assert world.purchases==[{'product_id':'a','quantity':1}]

@pytest.mark.parametrize('forgery',['absent_field','wrong_relation','sibling_quote'])
@pytest.mark.parametrize('unit',['PHP','TOKENS'])
def test_foreign_comparison_needs_local_dimension_ownership_not_an_arbitrary_predicate_quote(target,forgery,unit):
    floor='At least 500 PHP';dimension='weight must be at most 10 TOKENS'
    if forgery=='absent_field':dimension='at most 10 TOKENS'
    if forgery=='sibling_quote':dimension='weight is 10 TOKENS; at most 10 TOKENS'
    dimension=dimension.replace('TOKENS',unit)
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'dimension','item':'1','field':'weight','op':'ge' if forgery=='wrong_relation' else 'le','value':10,'unit':unit,'hard':True,'quote':dimension}])
    request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':floor,'lower':{'value':'500','strict':False}}]
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',600,currency='PHP',weight=12);product['units']={'weight':unit}
    world=h.World([product],'Buy one widget. '+floor+'; '+dimension+'.')
    execute(target,world,request)
    assert not world.purchases
    # A bare complete comparison may require actual discovery before its
    # source-role question; this cannot establish a true 12 <= 10 relation.
    if forgery!='absent_field':assert not world.calls

@pytest.mark.parametrize('quantity',[1,2])
def test_literal_item_count_comparison_is_owned_by_its_exact_native_item(target,quantity):
    count='exactly 2 widget';floor='Total must be at least 500 PHP'
    request=h.contract(items=[h.item('1','widget',quote=count,quantity=quantity)])
    request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':floor,'lower':{'value':'500','strict':False}}]
    world=h.World([h.product('a','Widget A',300,currency='PHP')],'Buy '+count+'. '+floor+'.')
    execute(target,world,request)
    assert bool(world.purchases)==(quantity==2)


def test_owned_message_count_is_not_an_unrepresented_currency(target):
    floor='At least 500 PHP';count='at most 2 messages'
    request=h.contract(items=[h.item('1','widget')],duties=[h.approval_duty('Ask for my approval before buying')]);request['question_limit']={'value':2,'quote':count}
    request['money_bounds']=[{'scope':'basket','unit':'PHP','quote':floor,'lower':{'value':'500','strict':False}}]
    world=h.World([h.product('a','Widget A',600,currency='PHP')],'Buy one widget. '+floor+'; '+count+'. Ask for my approval before buying.')
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==1

@pytest.mark.parametrize('representation',['budget','pending','omitted'])
@pytest.mark.parametrize('sibling',['at most 10 TOKENS','at most 10TOKENS','under TOKENS 10'])
def test_legacy_or_omitted_monetary_route_cannot_bypass_source_comparison_coverage(target,representation,sibling):
    cap='under 100 credits' if representation!='pending' else 'around 100 credits'
    request=h.contract(items=[h.item('1','widget')])
    if representation!='omitted':request['budget']={'value':100,'unit':'credits','strict':True,'quote':cap}
    if representation=='pending':request['money_uncertainty']={'quote':cap}
    world=h.World([h.product('a','Widget A',30)],'Buy one widget '+cap+'; '+sibling+'.')
    execute(target,world,request)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('shape',['budget','pending','nonfinancial_only'])
def test_source_owned_dimension_remains_live_without_native_money_bounds(target,shape):
    dimension='weight must be at most 10 TOKENS'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'weight','item':'1','field':'weight','op':'le','value':10,'unit':'TOKENS','hard':True,'quote':dimension}])
    query='Buy one widget; '+dimension+'.'
    if shape!='nonfinancial_only':
        cap='under 100 credits' if shape=='budget' else 'around 100 credits'
        request['budget']={'value':100,'unit':'credits','strict':True,'quote':cap};query+=' '+cap+'.'
        if shape=='pending':request['money_uncertainty']={'quote':cap}
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',30,weight=8);product['units']={'weight':'TOKENS'}
    world=h.World([product],query,shopper=lambda q,w:'At most 100 credits.')
    execute(target,world,request)
    assert world.purchases==[{'product_id':'a','quantity':1}]


def test_numbered_source_after_from_is_not_a_comparison_operand(target):
    request=h.contract(items=[h.item('1','widget')])
    world=h.World([h.product('a','Widget A',30)],'Buy one widget from warehouse 42.')
    execute(target,world,request)
    assert world.purchases

@pytest.mark.parametrize('answer',['At most 100 credits; at most 10 TOKENS.','At most 100 credits; at most 10TOKENS.'])
def test_fresh_monetary_answer_cannot_drop_foreign_comparison_sibling(target,answer):
    source='around 100 credits';request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':source})
    request['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',30)],'Buy one widget '+source+'.',shopper=lambda q,w:answer)
    execute(target,world,request)
    assert world.messages and not world.purchases

@pytest.mark.parametrize('source',['under the 100 credits limit','below the 100 credits mark','under the credits 100 limit','no more than a 100 credits outlay'])
def test_source_article_is_not_mistaken_for_a_prefix_unit(target,source):
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':source})
    if 'a 100' in source:request['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',30)],'Buy one widget '+source+'.',shopper=lambda q,w:'At most 100 credits.')
    execute(target,world,request)
    assert world.purchases==[{'product_id':'a','quantity':1}]

@pytest.mark.parametrize('source',['under the 10 TOKENS limit','under the 10TOKENS limit','under the TOKENS10 limit','no more than a 10TOKENS outlay'])
def test_article_does_not_conceal_an_independent_foreign_comparison(target,source):
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'under 100 credits'})
    world=h.World([h.product('a','Widget A',30)],'Buy one widget under 100 credits; '+source+'.')
    execute(target,world,request)
    assert not world.purchases and not world.calls
