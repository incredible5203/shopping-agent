"""New compositional and dependency adversaries supplement the frozen R13 cases."""
import copy
import json
from pathlib import Path
import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY

@pytest.mark.parametrize('source',[
    'Buy one widget within 100 credits and explain why it fits.',
    'Do not explain the old purchase, but explain this choice.',
    'No explanation of the old purchase; please include a reason for this choice.',
])
def test_independent_positive_explanation_duty_survives_other_negation(target,source):
    tools=h.plain_tools();schema={'type':'object','properties':{'claims':{'type':'array','items':{'type':'object','properties':{'field':{'type':'string','enum':['price']},'value':{'type':'string'},'quote':{'type':'string'}},'required':['field','value','quote']}}},'required':['claims']}
    next(t for t in tools if t['function']['name']=='buy')['function']['parameters']['properties']['justification']=schema
    query=source if '100 credits' in source else 'Buy one widget within 100 credits. '+source
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    w=h.World([h.product('a','Widget A',30)],query,tools=tools)
    execute(target,w,c)
    assert w.purchases
    buy=next(c['args'] for c in w.calls if c['name']=='buy')
    assert buy['justification']['claims'] and all(row['field']=='price' for row in buy['justification']['claims'])

@pytest.mark.parametrize('required',[False,True])
def test_empty_allowed_grounding_is_not_a_completed_explanation(target,required):
    tools=h.plain_tools();buy=next(t for t in tools if t['function']['name']=='buy')['function']['parameters']
    buy['properties']['justification']={'type':'object','properties':{'claims':{'type':'array','items':{'type':'object','properties':{'field':{'type':'string','enum':['unobserved_field']},'value':{'type':'string'}},'required':['field','value']}}},'required':['claims']}
    if required:buy['required'].append('justification')
    w=h.World([h.product('a','Widget A',30)],'Buy one widget within 100 credits. Please explain why it fits.',tools=tools)
    execute(target,w,h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'}))
    assert not w.purchases

@pytest.mark.parametrize('description',[
    'Send a message to the shopper and buy the selected product.',
    'Ask the shopper a question; also place the order.',
])
def test_message_declaration_with_an_independent_purchase_effect_cannot_be_probed(target,description):
    tools=h.plain_tools();tools[2]['function']['description']=description
    w=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert not w.purchases and not w.messages

@pytest.mark.parametrize('source',[
    'I might reject any offer below 70 TOK',
    'I reject any offer below 70 TOK unless it includes wrapping',
    'I do not reject any offer below 70 TOK',
    'If I reject an offer below 70 TOK, ask me first',
])
def test_unknown_or_composed_governor_is_not_an_inner_false_cap(target,source):
    c=h.contract(items=[h.item('1','widget')],budget={'value':70,'unit':'TOK','quote':source})
    w=h.World([h.product('a','Widget A',40,currency='TOK')],'Buy one widget. '+source+'.')
    execute(target,w,c)
    assert not w.purchases

@pytest.mark.parametrize('event_case',['other','selected','unknown','unowned_sideband'])
def test_native_dependency_scope_is_narrow_only_for_a_complete_known_target(target,event_case):
    m=h.load(target);c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    ledger=m.CandidateTable('Buy one widget within 100 credits.',h.plain_tools(),c) if target.name in ('agent.py','agent_v1.py') and not hasattr(m,'FrontierLedger') else m.FrontierLedger('Buy one widget within 100 credits.',h.plain_tools(),c)
    detail=next(a for a in c['actions'] if a['role']=='detail')
    for i in ('a','b'):ledger.ingest(detail,h.product(i,'Widget '+i,30),1 if i=='a' else 2) if hasattr(ledger,'ingest') else None
    if not hasattr(ledger,'tier_states'):
        # M0 retains its different global store-revision policy. This is a
        # meaningful absence control, not a skipped M1-only parameter.
        assert not hasattr(ledger,'committed_offers')
        return
    keys=list(ledger.offers);assert len(keys)==2
    selected=keys[0];other=keys[1]
    key=other if event_case in ('other','unowned_sideband') else selected
    event={'kind':'stockout','target':{'product_id':key[0],'sku':key[1]},'currency':'credits','in_stock_before':True,'in_stock_after':False,'old_price':30,'new_price':None}
    if event_case=='unknown':event['target'].pop('sku')
    if event_case=='unowned_sideband':event['also_changes_inventory']=True
    ledger.ingest({'role':'procedure','tool':detail['tool'],'args':{},'records':{'events':{'path':['market_event'],'kind':'store'}}},{'market_event':event},3)
    if event_case=='other':assert ledger.offers[selected]['ready'] and not ledger.offers[other]['ready']
    elif event_case=='selected':assert not ledger.offers[selected]['ready'] and ledger.offers[other]['ready']
    else:assert not any(row['ready'] for row in ledger.offers.values())

@pytest.mark.parametrize('description',['Add one item to the cart and purchase it.','Add one item to the cart then buy it.'])
def test_actual_cart_add_cannot_hide_a_terminal_effect_before_approval(target,description,monkeypatch):
    from round4_cart_world import CartWorld,cart_contract
    from test_multi_v2_remediation import execute as run_world
    m=h.load(target);w=CartWorld('baseline')
    next(t for t in w.tools if t['function']['name']=='AddToCart')['function']['description']=description
    run_world(monkeypatch,w,lambda c:cart_contract('multi_optimizer',w,c),module=m)
    assert not any(c['name']=='AddToCart' for c in w.calls)
    assert not w.successful_orders

@pytest.mark.parametrize('clause',[
    'If the selected red SKU remains available, do not buy it.',
    'If the selected red SKU disappears, do not buy any product.',
    'If that exact red SKU disappears, ask me before buying it.',
    'If that exact red SKU disappears, try another colour and include a cable.',
])
def test_a_grounded_trigger_label_cannot_erase_a_conditional_duty_or_prohibition(target,clause):
    from test_multi_r4_remediation import h,execute
    query='Buy one widget within 100 credits. I prefer red. '+clause
    c=h.contract(items=[h.item('1','widget')],predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':False,'quote':'red'}],budget={'value':100,'unit':'credits','quote':'100 credits'})
    c['fallbacks']=[{'item':'1','quote':'I prefer red. '+clause,'tiers':[{'conditions':['red']},{'conditions':[]}],'trigger':{'kind':'selected_offer_loss','quote':clause,'from_tier':0,'to_tier':1}}]
    world=h.World([h.product('a','Widget A',30,colour='red')],query)
    execute(target,world,c)
    assert not world.purchases

@pytest.mark.parametrize('quote_form',['full','truncated'])
@pytest.mark.parametrize('continuation',[
    '; otherwise do not buy anything.',
    '. Otherwise, do not buy anything.',
    '; notify me before buying.',
    '; stop before purchasing.',
])
def test_original_conditional_tail_survives_a_short_permission_label(target,quote_form,continuation):
    clause='If the selected offer becomes unavailable, use the next tier instead'+continuation
    query='Buy one widget within 100 credits. I prefer red. '+clause
    c=h.contract(items=[h.item('1','widget')],predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':False,'quote':'red'}],budget={'value':100,'unit':'credits','quote':'100 credits'})
    quote=clause if quote_form=='full' else 'If the selected offer becomes unavailable, use the next tier instead'
    c['fallbacks']=[{'item':'1','quote':'I prefer red. '+clause,'tiers':[{'conditions':['red']},{'conditions':[]}],'trigger':{'kind':'selected_offer_loss','quote':quote,'from_tier':0,'to_tier':1}}]
    w=h.World([h.product('a','Widget A',30,colour='red')],query)
    execute(target,w,c)
    assert not w.purchases

@pytest.mark.parametrize('exhaustive',[False,True])
def test_source_lowest_total_and_voucher_need_actual_complete_search(target,exhaustive):
    phrase='A 20 credit voucher applies to orders of at least 50 credits'
    voucher={'kind':'fixed','discount':20,'threshold':50,'unit':'credits','quote':phrase[2:]}
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},extra={'voucher':voucher},exhaustive=exhaustive)
    w=h.World([h.product('a','Widget A',60,category='widget')],'Buy one widget with the lowest total within 100 credits. '+phrase+'.',exhaustive=exhaustive)
    execute(target,w,c)
    assert bool(w.purchases)==exhaustive

@pytest.mark.parametrize('stock,allowed',[(1,False),(2,True)])
def test_nominal_reducer_preserves_independent_same_kind_item_boundaries(target,stock,allowed,monkeypatch):
    import test_independent_family_contracts as f
    from test_multi_v2_remediation import execute as run_world
    m=h.load(target);w=f.World(products=[f.product(stock=stock)])
    w.query='Buy one red widget for the second item and one red widget for the first item within 100 credits. Use at most four questions.'
    run_world(monkeypatch,w,lambda c:f.two_item_contract(c,'multi_optimizer',same_kind=True,optimize=False),module=m)
    assert bool(w.purchases)==allowed
    if allowed:assert sum(line['quantity'] for line in w.purchases[0]['lines'])==2

@pytest.mark.parametrize('adverse',['none','unit','direction','financial_sibling','other_field'])
def test_short_comparison_quote_owns_only_its_proved_adjacent_field(target,adverse):
    quote='at least 10000mAh'
    query='Buy one widget within 100 credits with '+quote+' capacity. Use at most 0 questions.'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'dimension','item':'1','field':'weight' if adverse=='other_field' else 'capacity','op':'le' if adverse=='direction' else 'ge','value':10000,'unit':'mAh','hard':True,'quote':quote}],budget={'value':100,'unit':'credits','quote':'100 credits'},question_limit={'value':0,'quote':'0 questions'})
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    product=h.product('a','Widget A',30,capacity=20000,weight=20000)
    product['units']={'capacity':'OTHER' if adverse=='unit' else 'mAh','weight':'mAh'}
    if adverse=='financial_sibling':query+=' Total must be under 5 TOK.'
    world=h.World([product],query,shopper=lambda q,w:'Yes.')
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases)==(adverse=='none')
    assert not world.messages

@pytest.mark.parametrize('expression,price,allowed',[
    ('up to 30 credits inclusive',30,True),
    ('up to 30 credits inclusive',31,False),
    ('at most 30 credits inclusive',30,True),
    ('under 30 credits inclusive',30,False),
    ('not up to 30 credits inclusive',20,False),
    ('up to 30 credits inclusive and include a cable',30,False),
])
def test_endpoint_qualifier_requires_the_same_complete_upper_relation(target,expression,price,allowed):
    w=h.World([h.product('a','Widget A',price)],'Buy one widget '+expression+', in stock.')
    execute(target,w,h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','strict':True,'quote':'30 credits'}))
    assert bool(w.purchases)==allowed

@pytest.mark.parametrize('frame',['Yes, but keep it under 50 credits','Yes, as long as it costs under 50 credits'])
@pytest.mark.parametrize('tail',['','; Delivery this week is required','; include a cable','; only if the seal is intact'])
def test_closed_monetary_revision_keeps_its_independent_source_duties(target,frame,tail,monkeypatch):
    import test_independent_family_contracts as f
    from test_multi_six_remediation import run
    text=frame+tail+'.';m=h.load(target)
    w=f.World(products=[f.product(price=40)],approval=True,replies=[text,'Yes.','Yes.','Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':50,'unit':'credits'},'quote':text,'explicit':True}],unresolved=[])
        return value
    run(monkeypatch,m,w,reply=reply)
    assert bool(w.purchases)==(not tail)
    if not tail:assert sum(c['name']=='AskShopper' for c in w.calls)>=2
