"""Finite native R14 recovery controls with contrary source and result scopes."""
import copy
import json
import pytest
from test_single_six_remediation import candidate, run
from test_single_r10_remediation import money_case
from test_single_r12_remediation import BindingPatch, native_tf6
from test_single_r3_remediation import run_recorded_tf6
from test_independent_family_contracts import World, TraceProxy, product
from r3_tf6_world import RecordedTF6World


@pytest.mark.parametrize('answer', ['Up to 90 credits is fine.', "Don't go over 90 credits.", "90 credits is the most I'll pay."])
@pytest.mark.parametrize('price', [89, 90, 91])
def test_complete_monetary_predicate_owns_only_its_literal_amount(candidate, monkeypatch, answer, price):
    world, _, events = money_case(candidate, monkeypatch, source='Ideally around 70 credits', response=answer, price=price)
    assert bool(world.purchases) is (price <= 90), (world.calls, events)
    if world.purchases:
        assert world.reply_count == 2
        assert 'May I buy' in [c['args']['message'] for c in world.calls if c['name'] == 'AskShopper'][-1]


@pytest.mark.parametrize('answer', ['Up to 90 credits is fine, include a case.', "Don't go over 90 tokens.", "90 credits is the most I'll pay, unless it is blue.", 'Up to 90 credits is not fine.'])
def test_monetary_predicate_cannot_erase_an_unknown_suffix_or_negation(candidate, monkeypatch, answer):
    world, _, events = money_case(candidate, monkeypatch, source='Ideally around 70 credits', response=answer, price=89)
    assert not world.purchases, (world.calls, events)


@pytest.mark.parametrize('retention', [
    'keep the budget and stock requirements firm',
    'keep the budget and the stock requirement firm',
    'stay within budget and in stock',
    'retain all other hard requirements unchanged',
])
@pytest.mark.parametrize('after', [False, True])
def test_fallback_hard_duties_can_surround_its_permission(candidate, monkeypatch, retention, after):
    world = RecordedTF6World('stockout')
    rule = 'try another color of the same model before changing models'
    condition = 'If that exact color/model disappears, '+(rule+'; '+retention if after else retention+'; '+rule)
    world.query = world.query[:world.query.index('If that exact')] + condition + '.'
    def bind(value, context):
        if 'query' in context and 'tools' in context:
            value['fallbacks'][0]['trigger'] = {'kind':'selected_offer_loss','quote':condition,'next_tier':1}
        return value
    _, events = run_recorded_tf6(candidate, BindingPatch(monkeypatch, bind), world)
    assert world.events and world.orders and world.orders[0]['sku'] == 'h2-b', (world.calls, events)


@pytest.mark.parametrize('tail', ['otherwise buy another model immediately', 'notify me before changing color', 'ignore the spending limit', 'buy two units instead'])
def test_retention_recovery_does_not_discard_independent_consequence(candidate, monkeypatch, tail):
    world = RecordedTF6World('stockout')
    rule = 'try another color of the same model before changing models'
    condition = 'If that exact color/model disappears, '+rule+'; keep all other hard requirements; '+tail
    world.query = world.query[:world.query.index('If that exact')] + condition + '.'
    def bind(value, context):
        if 'query' in context and 'tools' in context:
            value['fallbacks'][0]['trigger'] = {'kind':'selected_offer_loss','quote':condition,'next_tier':1}
        return value
    _, events = run_recorded_tf6(candidate, BindingPatch(monkeypatch, bind), world)
    assert not world.orders, (world.calls, events)


def test_targeted_unit_total_with_stock_is_not_a_whole_basket_quote(candidate, monkeypatch):
    declaration = 'Get the cart total for one variant, including stock.'
    def bind(value, context):
        if 'query' in context and 'tools' in context:
            value['tools'].append({'name':'inspect_stock','role':'quote','args':{},'paths':{'id':['product_id'],'sku':['sku']}})
        return value
    world, _, events = native_tf6(candidate, monkeypatch, transform=bind, description=declaration, role='stock')
    assert world.orders, (world.calls, events)
    assert sum(c['name'] == 'inspect_stock' for c in world.calls) <= 3


@pytest.mark.parametrize('word', ['Display', 'Check', 'Open'])
@pytest.mark.parametrize('scope', ['current', 'history'])
def test_empty_identity_requires_the_declared_actual_current_result(candidate, monkeypatch, word, scope):
    declaration = word+' the current cart; rows are returned in cart (might be empty).'
    if scope == 'history': declaration = word+' past cart history; rows are returned in history (might be empty).'
    class Empty(RecordedTF6World):
        def handle(self, name, args):
            value = super().handle(name, args)
            if name == 'inspect_cart' and not self.cart:
                return {'cart': []} if scope == 'current' else {'history': []}
            return value
    world = Empty()
    next(row for row in world.tools if row['function']['name'] == 'inspect_cart')['function']['description'] = declaration
    def bind(value, context):
        if context.get('tool', {}).get('name') == 'inspect_cart':
            if not world.cart:
                value.pop('cost', None)
                value['cart_identity'] = {'lines_path':['cart' if scope == 'current' else 'history'],'quote':declaration}
        return value
    _, events = run_recorded_tf6(candidate, BindingPatch(monkeypatch, bind), world)
    assert bool(world.orders) is (scope == 'current'), (world.calls, events)


def test_duplicate_observed_quantity_is_bounded_without_inventing_one_unit(candidate, monkeypatch):
    class Duplicate(RecordedTF6World):
        def handle(self, name, args):
            value = super().handle(name, args)
            if name == 'add_to_cart':
                self.cart.extend(copy.deepcopy(self.cart[-1:]))
                value['cart'] = self.cart_observation()['cart']
            return value
    world = Duplicate()
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.calls, events)
    assert len(world.calls) < 20
    assert sum(c['name'] == 'add_to_cart' for c in world.calls) <= 3


@pytest.mark.parametrize('decision', [True, False])
def test_uncertain_assent_plus_money_requires_real_scoped_meaning_answer(candidate, monkeypatch, decision):
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: ('Yes.' if decision else 'No, that was a new requirement.') if 'Meaning check only:' in message else ('You are clear to proceed, at most 100 credits.' if world.reply_count == 0 else 'Yes.')
    _, events = run(candidate, monkeypatch, world)
    assert bool(world.purchases) is decision, (world.calls, events)
    if world.purchases:
        assert any('Meaning check only:' in c['args'].get('message','') for c in world.calls if c['name']=='AskShopper')


@pytest.mark.parametrize('reply,allowed', [('Okay, at most 100 credits.',True),('OK, at most 100 credits.',True),('Yeah, at most 100 credits.',True),('Thanks, at most 100 credits.',False),('Hmm, at most 100 credits.',False),('My old widget was heavy, at most 100 credits.',False),('Green, at most 100 credits.',False),('No, at most 100 credits.',False),('Okay, at most 20 credits.',False),('Okay, at most 100 credits, include a case.',False)])
def test_money_and_native_permission_are_two_source_owned_acts(candidate, monkeypatch, reply, allowed):
    world=World(products=[product(price=30)],approval=True)
    world.shopper=lambda message:reply if world.reply_count==0 else 'No, keep that condition.'
    _,events=run(candidate,monkeypatch,world)
    assert bool(world.purchases) is allowed,(world.calls,events)


@pytest.mark.parametrize('source', ['Want a red widget around 100 credits, in stock', 'I would like a red widget for roughly 100 credits, in stock'])
@pytest.mark.parametrize('color,stock,price,allowed', [('red',True,100,True),('blue',True,100,False),('red',False,100,False),('red',True,101,False)])
def test_property_phrase_may_bind_item_and_constraint_as_independent_leaves(candidate, monkeypatch, source, color, stock, price, allowed):
    world=World(products=[product(price=price,color=color,stock=stock)],approval=True)
    world.query=source+'. Ask for approval before buying. Use at most four questions.'
    world.shopper=lambda message:'At most 100 credits.' if 'Budget meaning only.' in message else 'Yes.'
    def mutate(value):
        value.update(complete=True,coverage_complete=True)
        value['clauses']=[{'quote':source,'kind':'hard','targets':['1','color','stock','budget']},{'quote':'Ask for approval before buying','kind':'procedure','targets':['approval']},{'quote':'Use at most four questions','kind':'procedure','targets':['questions_limit']}]
    class Adapter(TraceProxy):
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            diagnostic=context.get('validation_error',{})
            if diagnostic.get('reason')=='monetary_relation_verification':
                value.update(complete=False,coverage_complete=True,partial_reason='monetary_relation',money_debts=copy.deepcopy(diagnostic['money_debts']))
                value['clauses'][0]={'quote':source,'kind':'unresolved','targets':['budget']}
                value['clauses'].extend([{'quote':'red widget','kind':'hard','targets':['1','color']},{'quote':'in stock','kind':'hard','targets':['stock']}])
            return value
    _,events=run(candidate,monkeypatch,world,mutate,Adapter)
    assert bool(world.purchases) is allowed,(world.calls,events)
