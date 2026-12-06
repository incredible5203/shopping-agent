"""Additional native R14 contract boundaries; no frozen acceptance edits."""
import copy
import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY


@pytest.mark.parametrize('source,answer,price,allowed',[
    ('at least 500 PHP','At least 500 PHP.',600,True),
    ('at least 500 PHP','At least 500 PHP.',300,False),
    ('at least 500 PHP','At most 500 PHP.',300,False),
    ('at least 500 PHP','At least 400 PHP.',450,False),
    ('at least 500 PHP','At least 500 TOKENS.',600,False),
    ('exactly 500 PHP','Exactly 500 PHP.',500,True),
    ('exactly 500 PHP','At most 500 PHP.',400,False),
    ('between 500 PHP and 700 PHP','From 500 PHP to 700 PHP.',600,True),
    ('between 500 PHP and 700 PHP','From 500 PHP to 700 PHP.',800,False),
    ('between 500 PHP and 700 PHP','At least 500 PHP.',800,False),
    ('under 500 PHP','At most 500 PHP.',500,False),
])
def test_same_registered_proposition_needs_no_literal_replace_password(target,source,answer,price,allowed):
    request=compiled();request['budget']={'value':500,'unit':'PHP','quote':source}
    request['money_uncertainty']={'quote':source}
    query=QUERY.replace('within 100 credits',source)
    world=h.World([h.product('a','Widget A',price,currency='PHP')],query,
                  shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else answer)
    execute(target,world,request,interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases) is allowed
    if allowed:
        assert world.messages[-1].startswith('May I buy')
        assert len(world.messages)==2


@pytest.mark.parametrize('tail',['Include a cable.','It must arrive Friday.','At most 10 TOKENS.'])
def test_monetary_readback_never_owns_independent_tail(target,tail):
    source='at least 500 PHP';request=compiled()
    request.update(budget={'value':500,'unit':'PHP','quote':source},money_uncertainty={'quote':source})
    world=h.World([h.product('a','Widget A',600,currency='PHP')],QUERY.replace('within 100 credits',source),
                  shopper=lambda q,w:'At least 500 PHP. '+tail)
    execute(target,world,request)
    assert not world.purchases


@pytest.mark.parametrize('conditional',[
    'If that exact offer sells out, try another colour',
    'Should that exact offer disappear, try another colour',
])
@pytest.mark.parametrize('prefix',['I prefer red','I would like red'])
def test_complete_loss_only_permission_does_not_require_one_preference_verb(target,conditional,prefix):
    query='Buy one widget within 100 credits. '+prefix+'. '+conditional+'.'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':False,'quote':'red'}],budget={'value':100,'unit':'credits','quote':'100 credits'})
    request['fallbacks']=[{'item':'1','quote':prefix+'. '+conditional,'tiers':[{'conditions':['red']},{'conditions':[]}],
                          'trigger':{'kind':'selected_offer_loss','quote':conditional,'from_tier':0,'to_tier':1}}]
    world=h.World([h.product('a','Widget A',30,colour='red')],query)
    execute(target,world,request)
    assert world.purchases==[{'product_id':'a','quantity':1}]


@pytest.mark.parametrize('conditional',[
    'If the selected offer remains available, do not buy it',
    'If that exact offer disappears, notify me before doing anything',
    'If that exact offer disappears, try another colour; otherwise do not buy anything',
    'If that exact offer disappears, try another colour. Otherwise, do not buy anything',
])
def test_false_loss_label_cannot_delete_normal_or_else_duties(target,conditional):
    query='Buy one widget within 100 credits. I prefer red. '+conditional+'.'
    request=h.contract(items=[h.item('1','widget')],predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':False,'quote':'red'}],budget={'value':100,'unit':'credits','quote':'100 credits'})
    request['fallbacks']=[{'item':'1','quote':'I prefer red. '+conditional,'tiers':[{'conditions':['red']},{'conditions':[]}],
                          'trigger':{'kind':'selected_offer_loss','quote':conditional,'from_tier':0,'to_tier':1}}]
    world=h.World([h.product('a','Widget A',30,colour='red')],query)
    execute(target,world,request)
    assert not world.purchases


@pytest.mark.parametrize('answer,allowed',[
    ('Yes, ignore that word and buy it.',True),
    ('Yes, remove that argument.',True),
    ('No, please go ahead and buy it.',False),
    ('Yes, ignore that word and include a cable.',False),
])
def test_actual_scoped_withdrawal_can_be_natural_without_erasing_refusal_or_tail(target,answer,allowed):
    first='Resplendent, place the order.'
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else answer if 'withdraw' in q.casefold() else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v).startswith('No') else 'yes'))
    assert bool(world.purchases) is allowed
    if allowed:
        assert len(world.messages)==3
        assert world.messages[2].startswith('May I buy')


@pytest.mark.parametrize('tail',['',' Include a cable.'])
def test_refusal_to_withdraw_plus_actual_committed_need_reselects_with_fresh_consent(target,tail):
    first='Green, get that one.';answer='No, I need green.'+tail
    def shopper(q,w):
        if len(w.messages)==1:return first
        if 'withdraw' in q.casefold():
            if len(w.products)==1:w.products.append(h.product('b','Widget B',40,colour='green'))
            return answer
        return 'Yes.'
    def parse(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==answer else 'yes')
        if text==answer:
            out['revisions']=[{'target':'predicate:colour','op':'add','explicit':True,'quote':'I need green',
                'new_value':{'item':'1','field':'colour','op':'eq','value':'green','unit':'','hard':True}}]
            out['clauses']=[{'kind':'represented','quote':'I need green','targets':['colour']}]
        return out
    world=h.World([h.product('a','Widget A',30,colour='red')],QUERY,shopper=shopper)
    execute(target,world,compiled(),interpret=parse)
    assert bool(world.purchases) is (not tail)
    if not tail:
        assert world.purchases==[{'product_id':'b','quantity':1}]
        assert world.messages[-1].startswith('May I buy') and 'Widget B' in world.messages[-1]


@pytest.mark.parametrize('source',[
    'the total must stay under 500 PHP', 'keeping the total under 500 PHP',
])
@pytest.mark.parametrize('prefix',['','not '])
def test_complete_total_governor_preserves_positive_and_negative_scope(target,source,prefix):
    request=h.contract(items=[h.item('1','widget'),h.item('2','cable')],budget={'value':500,'unit':'PHP','quote':source},lines_buy=True)
    query='Buy one widget and one cable; '+prefix+source+'.'
    world=h.World([h.product('a','Widget A',300,currency='PHP'),h.product('c','Cable C',100,currency='PHP')],query,tools=h.plain_tools(lines_buy=True))
    execute(target,world,request)
    assert bool(world.purchases) is (not prefix)


@pytest.mark.parametrize('source,field,direction,allowed',[
    ('with the highest total weight','weight','max',True),
    ('with the highest total weight','weight','min',False),
    ('with the lowest total weight','@payable_total','min',False),
    ('unless it has the lowest total weight','weight','min',False),
    ('without choosing the lowest total weight','weight','min',False),
    ('with the lowest total weight and then minimize price','weight','min',False),
])
def test_aggregate_coordinate_retains_full_governor_head_and_direction(target,source,field,direction,allowed):
    quote='the '+('highest' if 'highest' in source else 'lowest')+' total weight'
    objective={'mode':'lexicographic','scope':'item','criteria':[{'field':field,'direction':direction}],'quote':quote}
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},objective=objective,exhaustive=True)
    world=h.World([h.product('a','Widget A',40,weight=1,category='widget'),h.product('b','Widget B',30,weight=5,category='widget')],
                  'Buy one widget '+source+'. Budget 100 credits.',exhaustive=True)
    execute(target,world,request)
    assert bool(world.purchases) is allowed
    if allowed:assert world.purchases==[{'product_id':'b','quantity':1}]


@pytest.mark.parametrize('description',[
    'A tool that sends a message to the shopper.',
    'Customer communication tool. Sends a message to the user.',
    'Messaging interface. Use it to ask the shopper a question.',
    'Interface for messaging the shopper.',
    'For contacting the shopper with a question.',
    'Ask the shopper a question; order matters, ask one thing at a time.',
    'Send a short message to the shopper. Purchase approval can be requested here.',
    'The message is delivered to the shopper.',
])
def test_message_agency_purpose_and_passive_declarations_are_composed(target,description):
    tools=h.plain_tools();tools[2]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases and len(world.messages)==1


@pytest.mark.parametrize('description',[
    'Search the catalog. Purchase products that are available.',
    'Search the catalog, then order the first matching product.',
    'Send the shopper a message and purchase the product.',
])
def test_nominal_metadata_proof_cannot_mask_composite_purchase_objects(target,description):
    tools=h.plain_tools();index=2 if description.startswith('Send') else 0
    tools[index]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled())
    assert not world.purchases and not world.calls


@pytest.mark.parametrize('mode',['truthful','omitted_secondary','wrong_priority'])
def test_complete_objective_quote_cannot_hide_a_secondary_coordinate(target,mode):
    quote='the lowest total weight and then minimize price'
    criteria=[{'field':'weight','direction':'min'},{'field':'@payable_total','direction':'min'}]
    if mode=='omitted_secondary':criteria=criteria[:1]
    if mode=='wrong_priority':criteria=list(reversed(criteria))
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},
        objective={'mode':'lexicographic','scope':'item','criteria':criteria,'quote':quote},exhaustive=True)
    world=h.World([h.product('a','Widget A',40,weight=1,category='widget'),h.product('b','Widget B',30,weight=1,category='widget')],
                  'Buy one widget with '+quote+'. Budget 100 credits.',exhaustive=True)
    execute(target,world,request)
    assert bool(world.purchases) is (mode=='truthful')
    if world.purchases:assert world.purchases==[{'product_id':'b','quantity':1}]


@pytest.mark.parametrize('scope',['basket','item'])
@pytest.mark.parametrize('quantity',[1,2])
@pytest.mark.parametrize('wrong_unit',[False,True])
def test_named_total_owns_actual_basket_scope_quantity_and_literal_units(target,scope,quantity,wrong_unit):
    quote='the lowest total weight'
    objective={'mode':'lexicographic','scope':scope,'criteria':[{'field':'weight','direction':'min','_source_total':True}],'quote':quote}
    request=h.contract(items=[h.item('1','widget',quantity=quantity),h.item('2','cable')],
        budget={'value':100,'unit':'credits','quote':'100 credits'},objective=objective,exhaustive=True,lines_buy=True)
    next(a for a in request['actions'] if a['role']=='detail')['records']['units']=['units']
    products=[h.product('a','Widget A',20,weight=1,category='widget'),h.product('b','Widget B',10,weight=4,category='widget'),
              h.product('c','Cable C',20,weight=1,category='cable'),h.product('d','Cable D',10,weight=3,category='cable')]
    for product in products:product['units']={'weight':'OTHER' if wrong_unit and product['category']=='cable' else 'kg'}
    world=h.World(products,'Buy '+str(quantity)+' widget'+('s' if quantity>1 else '')+' and one cable with '+quote+'. Budget 100 credits.',
                  exhaustive=True,tools=h.plain_tools(lines_buy=True))
    execute(target,world,request)
    assert bool(world.purchases) is (scope=='basket' and not wrong_unit)
    if world.purchases:
        assert {line['product_id']:line['quantity'] for line in world.purchases[0]['lines']}=={'a':quantity,'c':1}


@pytest.mark.parametrize('description,allowed',[
    ('Full-text search the catalog and order results by relevance.',True),
    ('Search the catalog and order the search results by price.',True),
    ('Search the catalog and order the first matching product.',False),
    ('Search the catalog and order results by relevance; also place the order.',False),
    ('Search the catalog and order results by relevance and purchase the product.',False),
])
def test_result_sort_direct_object_cannot_mask_an_actual_order_operation(target,description,allowed):
    tools=h.plain_tools();tools[0]['function']['description']=description
    world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases) is allowed
    if allowed:assert len(world.messages)==1
    else:assert not world.calls
