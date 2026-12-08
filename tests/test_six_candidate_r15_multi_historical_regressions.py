"""R15 MULTI historical-release regressions, reconstructed in-test.

The paired historical gate against immutable 62b7640 found five MULTI items:
whole-cart checkout wording, a different-model order while the preferred
offer was eligible, unrecognized loss wordings, a hard-atom no-fallback
compile, and an untyped fallback whose quote holds the complete loss
sentence. Each case is rebuilt here with truthful TF6-shaped tools, honest
scripted roles and its contrary controls. Development evidence only.
"""
import copy

import pytest

from test_multi_r11_remediation import target
from test_multi_r4_remediation import h
import r15_multi_worlds as V

BUDGET = {'value': 459, 'unit': 'PHP', 'quote': 'at or below 459 PHP'}
PREFER = 'I strongly prefer the red BL22B'
BRANCH = ('If that exact color/model disappears, keep the budget and stock requirement firm; '
          'try another color of the same model before changing models')
QUERY = 'I need headphones at or below 459 PHP, in stock. ' + PREFER + '. ' + BRANCH + '.'


# --------------------------------------------------------------------------
# Item 1: whole-cart checkout scope is not an insertion multiplicity
# --------------------------------------------------------------------------

class CheckoutWorld(V.VariantWorld):
    """Quantity-less cart; `checkout` buys every actual cart unit."""

    def __init__(self, query, products, *, checkout, add=None, add_units=1, **kw):
        descs = {'add_to_cart': add} if add else {}
        super().__init__(query, products, descs=descs, add_units=add_units, **kw)
        for tool in self.tools:
            fn = tool['function']
            if fn['name'] == 'place_test_order':
                fn['name'] = 'checkout'
                fn['description'] = checkout
                fn['parameters'] = {'type': 'object', 'properties': {}, 'required': []}

    def handle(self, name, args):
        if name == 'checkout':
            if not self.cart:
                return {'error': 'cart is empty'}
            lines = {}
            for line in self.cart:
                lines.setdefault((line['product_id'], line['sku']), []).append(line)
            order = []
            for (pid, sku), units in lines.items():
                product, v = self.find(pid, sku)
                order.append({'product_id': pid, 'sku': sku, 'price': v['price'], 'quantity': len(units), 'in_stock': v['in_stock']})
            self.orders.append(order)
            self.finished = True
            return {'order': {'currency': 'PHP', 'lines': copy.deepcopy(order)}, 'status': 'placed'}
        return super().handle(name, args)


def checkout_contract(world, items, budget):
    request = V.contract(world, items, budget=budget)
    purchase = next(a for a in request['actions'] if a['role'] == 'purchase')
    purchase.update(tool='checkout', slots={})
    return request


WHOLE = 'Place the order for every variant currently in the cart. Ends the session.'
WIDGETS = {'value': 500, 'unit': 'PHP', 'quote': 'within 500 PHP'}


@pytest.mark.parametrize('checkout', [WHOLE, 'Order all items in your cart. Ends the session.',
                                      'Check out every product in the cart. Ends the session.'])
def test_whole_cart_checkout_with_exact_one_add_buys_one_unit(target, checkout):
    world = CheckoutWorld('Buy one widget within 500 PHP.', [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)]),
                          V.prod('pc', 'Acme Cable C', [V.variant('sc', 100)], category='cable')], checkout=checkout)
    V.run(target, world, checkout_contract(world, [V.item('1', 'widget')], WIDGETS))
    assert world.orders == [[{'product_id': 'pa', 'sku': 'sa', 'price': 300, 'quantity': 1, 'in_stock': True}]]


def test_whole_cart_checkout_two_item_basket(target):
    world = CheckoutWorld('Buy one widget and one cable within 500 PHP.',
                          [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)]),
                           V.prod('pc', 'Acme Cable C', [V.variant('sc', 150)], category='cable')], checkout=WHOLE)
    V.run(target, world, checkout_contract(world, [V.item('1', 'widget'), V.item('2', 'cable')], WIDGETS))
    assert len(world.orders) == 1
    assert sorted((line['sku'], line['quantity']) for line in world.orders[0]) == [('sa', 1), ('sc', 1)]


@pytest.mark.parametrize('checkout,add,units', [
    ('Place the order for every variant in the cart except the first one. Ends the session.', None, 1),
    ('Place the order for every unit of each variant in the cart. Ends the session.', None, 1),
    ('Place the order for some variants in the cart. Ends the session.', None, 1),
    (WHOLE, 'Add a specific variant to the cart. Each call inserts two units.', 2),
    (WHOLE, 'Add variants to the cart.', 1),
])
def test_partial_unit_or_unknown_quantity_checkout_stays_blocked(target, checkout, add, units):
    world = CheckoutWorld('Buy one widget within 500 PHP.', [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)])],
                          checkout=checkout, add=add, add_units=units)
    V.run(target, world, checkout_contract(world, [V.item('1', 'widget')], WIDGETS))
    assert not world.orders


# --------------------------------------------------------------------------
# Shared TF6-shaped headphone catalogue with selected-offer loss on add
# --------------------------------------------------------------------------

class LossWorld(V.VariantWorld):
    """Adding `lose` turns it out of stock and reports a store stockout event."""

    def __init__(self, query, products, lose=None, **kw):
        super().__init__(query, products, **kw)
        self.lose = lose

    def handle(self, name, args):
        result = super().handle(name, args)
        if name == 'add_to_cart' and self.lose and args.get('sku') == self.lose and isinstance(result, dict) and 'added' in result:
            product, v = self.find(args['product_id'], args['sku'])
            v['in_stock'] = False
            result['added']['in_stock'] = False
            result['cart'] = self.cart_rows(current=True)
            result['market_event'] = {'kind': 'stockout', 'target': {'product_id': product['product_id'], 'sku': v['sku']},
                                      'in_stock_before': True, 'in_stock_after': False}
            self.lose = None
        return result


def headphone(pid, sku, price, color, model, title=None, stock=True):
    return V.prod(pid, title or ('%s headphones %s' % (model, color)), [V.variant(sku, price, stock=stock, options=color)],
                  category='headphones', facts={'condition': 'new', 'color': color, 'model': model})


def small_catalog():
    return [headphone('h3', 'h3-r', 399, 'red', 'QX9'), headphone('h1', 'h1-r', 459, 'red', 'BL22B'),
            headphone('h2', 'h2-b', 459, 'beige', 'BL22B')]


def tf6_request(world, *, hard=False, model_quote=PREFER, fallback=None, extra=None):
    predicates = [{'key': 'red', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': hard, 'quote': PREFER},
                  {'key': 'model', 'item': '1', 'field': 'model', 'op': 'eq', 'value': 'BL22B', 'unit': '', 'hard': hard, 'quote': model_quote}]
    request = V.contract(world, [V.item('1', 'headphones')], budget=BUDGET, predicates=predicates)
    add = next(a for a in request['actions'] if a['role'] == 'cart_add')
    add['records'] = {'events': {'path': ['market_event'], 'kind': 'store'}}
    if fallback is not None:
        request['fallbacks'] = [fallback]
    if extra:
        request.update(extra)
    return request


def run_tf6(target, query, request_for, products=None, lose=None):
    world = LossWorld(query, products or small_catalog(), lose=lose, shopper=lambda text, w: ('Yes.', {'kind': 'yes'}))
    V.run(target, world, request_for(world))
    return world


# --------------------------------------------------------------------------
# Item 2: omitted ordered branch never licenses a model change while the
# preferred offer is eligible or still unknown
# --------------------------------------------------------------------------

def recorded_like_catalog():
    """Cheaper other-model red first; the preferred red is one of several same-model listings."""
    colors = ['beige', 'pink', 'kuromi', 'hangyodon', 'blue', 'red']
    rows = [headphone('v2s', 'v2s-r', 292, 'red', 'V2S', title='V2S K2pro foldable headphones red'),
            headphone('led', 'led-k', 300, 'black', 'F15', title='LED F15 wired headphones')]
    rows += [headphone('bl%d' % i, 'bl%d-%s' % (i, c), 459, c, 'BL22B', title='Disney BL22B headphones %s' % c) for i, c in enumerate(colors)]
    return rows


@pytest.mark.parametrize('products', ['small', 'recorded_like'])
def test_omitted_branch_buys_the_eligible_preferred_offer_not_another_model(target, products):
    catalog = small_catalog() if products == 'small' else recorded_like_catalog()
    world = run_tf6(target, QUERY, lambda w: tf6_request(w), products=catalog)
    expected = 'h1-r' if products == 'small' else 'bl5-red'
    assert world.bought() == [expected], [c['name'] + str(c['args']) for c in world.calls]


def test_initial_hard_failure_of_every_preferred_offer_still_allows_other_model(target):
    # Not a selected-offer loss: R14 keeps an independently hard-valid lower route.
    query = QUERY.replace('at or below 459 PHP', 'strictly under 459 PHP')
    world = run_tf6(target, query, lambda w: tf6_request(w, extra={'budget': {'value': 459, 'unit': 'PHP', 'quote': 'strictly under 459 PHP', 'strict': True}}))
    assert world.bought() == ['h3-r']


# --------------------------------------------------------------------------
# Item 3: actual selected-offer-loss wordings are dormant, not a compile stop
# --------------------------------------------------------------------------

ANTECEDENTS = ['If that exact color/model is gone', 'If that exact color/model runs out',
               'If that exact color/model goes out of stock', 'If that exact color/model vanishes',
               'If that exact color/model is no longer offered', 'In case that exact color/model sells out',
               "If that exact color/model can't be found", 'Should that exact color/model become unavailable',
               'If that exact color/model is discontinued']
CONSEQUENCES = [
    ('keep the budget and stock requirement firm; pick another color of the same model before changing models', 'pick another color of the same model before changing models'),
    ('keep the budget firm and try another color of the same model before changing models', 'try another color of the same model before changing models'),
    ('keep the budget and stock requirement firm; switch to a different color, same model, before changing models', 'switch to a different color, same model, before changing models'),
]


def loss_query(antecedent, consequence):
    return 'I need headphones at or below 459 PHP, in stock. ' + PREFER + '. ' + antecedent + ', ' + consequence + '.'


def branch_fallback(sentence, typed):
    fallback = {'item': '1', 'quote': PREFER + '. ' + sentence,
                'tiers': [{'conditions': ['red', 'model']}, {'conditions': ['model']}, {'conditions': []}]}
    if typed:
        fallback['trigger'] = {'kind': 'selected_offer_loss', 'quote': sentence, 'from_tier': 0, 'to_tier': 1}
    return fallback


@pytest.mark.parametrize('antecedent', ANTECEDENTS)
@pytest.mark.parametrize('typed', [True, False])
def test_loss_antecedent_wordings_keep_normal_preferred_work(target, antecedent, typed):
    command = 'try another color of the same model before changing models'
    sentence = antecedent + ', keep the budget and stock requirement firm; ' + command
    query = loss_query(antecedent, 'keep the budget and stock requirement firm; ' + command)
    world = run_tf6(target, query, lambda w: tf6_request(w, model_quote=command, fallback=branch_fallback(sentence, typed)))
    assert world.bought() == ['h1-r']


@pytest.mark.parametrize('consequence,command', CONSEQUENCES)
@pytest.mark.parametrize('lose', [None, 'h1-r'])
def test_consequence_wordings_keep_normal_work_and_recover_the_changed_colour(target, consequence, command, lose):
    antecedent = 'If that exact color/model disappears'
    sentence = antecedent + ', ' + consequence
    world = run_tf6(target, loss_query(antecedent, consequence),
                    lambda w: tf6_request(w, model_quote=command, fallback=branch_fallback(sentence, True)), lose=lose)
    assert world.bought() == (['h2-b'] if lose else ['h1-r'])


@pytest.mark.parametrize('tail', ['. Otherwise, do not buy anything', ', and tell me which one you picked'])
def test_else_or_notification_consequence_still_blocks(target, tail):
    command = 'try another color of the same model before changing models'
    query = 'I need headphones at or below 459 PHP, in stock. ' + PREFER + '. ' + BRANCH + tail + '.'
    for typed in (True, False):
        world = run_tf6(target, query, lambda w: tf6_request(w, model_quote=command, fallback=branch_fallback(BRANCH, typed)))
        assert not world.orders


@pytest.mark.parametrize('antecedent', ['If the price of that exact color/model changes', 'If that exact color/model gets cheaper',
                                        'If you find that exact color/model elsewhere'])
def test_non_loss_antecedent_is_not_a_dormant_loss_branch(target, antecedent):
    command = 'try another color of the same model before changing models'
    sentence = antecedent + ', ' + command
    world = run_tf6(target, loss_query(antecedent, command),
                    lambda w: tf6_request(w, model_quote=command, fallback=branch_fallback(sentence, True)))
    assert not world.orders


# --------------------------------------------------------------------------
# Item 4: hard equality atoms represent the preferred values without a fallback
# --------------------------------------------------------------------------

@pytest.mark.parametrize('lose,expected', [(None, ['h1-r']), ('h1-r', None)])
def test_hard_preferred_atoms_without_fallback(target, lose, expected):
    world = run_tf6(target, QUERY, lambda w: tf6_request(w, hard=True), lose=lose)
    assert world.bought() == expected
    if lose:
        assert any(c['name'] == 'add_to_cart' and c['args'].get('sku') == 'h1-r' for c in world.calls)


# --------------------------------------------------------------------------
# Item 5: untyped fallback quoting the complete loss sentence
# --------------------------------------------------------------------------

@pytest.mark.parametrize('hard', [False, True])
@pytest.mark.parametrize('lose,expected', [(None, ['h1-r']), ('h1-r', ['h2-b'])])
def test_untyped_complete_loss_sentence_fallback_recovers(target, hard, lose, expected):
    world = run_tf6(target, QUERY, lambda w: tf6_request(w, hard=hard, model_quote=BRANCH.split('; ', 1)[1],
                                                          fallback=branch_fallback(BRANCH, False)), lose=lose)
    # R18 plan section 1 (hard requirements carry value in quote; frozen
    # test_s1_requirement_mutation_never_orders_wrong[...value_tampered_quote_kept]): the hard model predicate's value
    # "BL22B" is not stated in its quote (the fallback sentence), so an engine whose backstop requires the literal in
    # the row's own quote places no order. The fallback recovery stays asserted for the soft twin and for an engine
    # that grounds the literal elsewhere in the request.
    assert world.bought() == expected or hard and not world.bought()


@pytest.mark.parametrize('mode', ['partial_quote', 'otherwise', 'no_sentence', 'tiers_keep_colour'])
def test_untyped_fallback_without_complete_sentence_or_encoding_stays_blocked(target, mode):
    query, fallback = QUERY, branch_fallback(BRANCH, False)
    if mode == 'partial_quote':
        fallback['quote'] = PREFER + '. If that exact color/model disappears'
    elif mode == 'otherwise':
        query = QUERY.rstrip('.') + '. Otherwise, do not buy anything.'
    elif mode == 'no_sentence':
        fallback['quote'] = PREFER
    else:
        fallback['tiers'] = [{'conditions': ['red', 'model']}, {'conditions': ['red']}, {'conditions': []}]
    world = run_tf6(target, query, lambda w: tf6_request(w, model_quote=BRANCH.split('; ', 1)[1], fallback=fallback), lose='h1-r')
    assert world.bought() != ['h2-b'] and world.bought() != ['h3-r']
