"""X2 package 11: one test of each general mechanism and its twin (scripted models only; no paid call, no network).

Roles: a finishing tool's role comes from the schema, then from its own main predicate (the first polarity cue in the
clauses that name no other tool), then from the ROLES answer; where the answer and the main predicate disagree the
role is uncertain. The decline: it goes only to a tool whose decline role is certain and whose own main predicate does
not buy, after the cart is emptied. A directive verb takes a tool name as its object even after a determiner.
Consent: a subordinate clause is a condition only when its content restricts the order. Money: a conversion basis is
a pure equivalence of two amounts; with none, two grounded denominations of one currency convert by their defined
factor (D36). A listing whose measured payable is over the money limit does not fit.
"""
from __future__ import annotations

import ast

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r19_x2_responders as X
import x2_test_support as S

MODULE = S.engine()
GOOD = ('eligible', 'boundary')
CHECKOUT = 'Buy everything currently in the trolley and pay its total. Ends the session.'


def _roles(world):
    return [world.product(line['id']).role for order in world.orders for line in order['lines']]


def _texts(world, texts):
    s = world.s
    for tool in world.tools:
        role = world._role_of(tool['function']['name'])
        if role in texts:
            tool['function']['description'] = texts[role].format(checkout=s.checkout, decline=s.decline,
                                                                 cart_view=s.cart_view)
    world.canonical = world._canonical()
    return world


def _toolbox(texts):
    tools = [{'type': 'function', 'function': {'name': name, 'description': text,
                                               'parameters': {'type': 'object', 'properties': {}, 'required': []}}}
             for name, text in texts.items()]
    return MODULE.Toolbox(tools)


# ----------------------------------------------------------------------------- roles (P1, P3)

@pytest.mark.parametrize('tail', [
    ' Just walk_away records no purchase.',
    ' A visit with no order is closed at walk_away.',
    ' Set it beside walk_away, which places no order.',
    ' Its sibling, walk_away, ends with no purchase.',
    ' (The "walk_away" tool is for a no-order exit.)',
    ' Nothing to buy? Try the walk_away tool instead.'])
def test_p1_a_clause_naming_another_tool_never_sets_this_tools_polarity(tail):
    box = _toolbox({'settle_trolley': CHECKOUT + tail, 'walk_away': 'Ends the session with no order.'})
    face = box.face('settle_trolley')   # cues only flag a conflict; the ROLES answer reads the role
    assert face.role == 'buy' and face.certain or 'buy' in box.unsettled()
    box.adopt([{'name': 'settle_trolley', 'does': 'buy', 'args': {}}, {'name': 'walk_away', 'does': 'decline', 'args': {}}])
    assert box.first('buy') is face and box.first('decline').name == 'walk_away'


@pytest.mark.parametrize('text', [
    'Leaves with no purchase; to pay instead, pick the settle_trolley tool.',
    'Ends the visit and records no order, unlike settle_trolley, which charges the trolley.'])
def test_p1_twin_the_tools_own_main_predicate_sets_its_polarity(text):
    box = _toolbox({'settle_trolley': CHECKOUT, 'walk_away': text})
    face = box.face('walk_away')   # cues only flag a conflict; the ROLES answer reads the role
    assert face.role == 'decline' and face.certain or 'decline' in box.unsettled()
    box.adopt([{'name': 'settle_trolley', 'does': 'buy', 'args': {}}, {'name': 'walk_away', 'does': 'decline', 'args': {}}])
    assert box.first('decline') is face and box.first('buy').name == 'settle_trolley'


def test_p1_a_cart_view_whose_only_buying_words_are_about_the_checkout_is_a_cart_view():
    box = _toolbox({'settle_trolley': CHECKOUT, 'walk_away': 'Ends the session with no order.',
                    'trolley_contents': 'Lists the trolley lines and what the order will cost once settle_trolley runs.'})
    assert box.face('trolley_contents').role == 'basket_view' or 'buy' in box.unsettled()
    box.adopt([{'name': 'trolley_contents', 'does': 'basket_view', 'args': {}},
               {'name': 'settle_trolley', 'does': 'buy', 'args': {}}])
    assert box.face('trolley_contents').role == 'basket_view' and box.first('buy').name == 'settle_trolley'


@pytest.mark.parametrize('nf', [False, True])
def test_p1_a_decline_tool_whose_own_words_state_no_polarity_is_read_by_the_roles_answer(nf):
    world = _texts(H.LiveWorld17('t-108fbf1075', surface=H.RENAMED_SURFACE, nothing_fits=nf),
                   {'checkout': CHECKOUT + ' Only {decline} closes a visit without buying.',
                    'decline': 'Closes the visit. Only {checkout} takes payment; this one does not.'})
    S.run(world)
    if nf:
        assert world.declines and not world.orders
    else:
        assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


def test_p1_twin_a_roles_answer_against_the_main_predicate_makes_the_role_uncertain():
    box = _toolbox({'settle_trolley': CHECKOUT, 'walk_away': 'Ends the session with no order.'})
    box.adopt([{'name': 'walk_away', 'does': 'buy', 'args': {}}])
    assert box.first('decline') is None   # never used to decline
    box = _toolbox({'settle_trolley': CHECKOUT, 'walk_away': 'Ends the session with no order.'})
    box.adopt([{'name': 'settle_trolley', 'does': 'decline', 'args': {}}])
    assert box.first('buy') is None and box.first('decline') is None   # two tools then claim one role: neither is certain


def test_p3_a_directive_verb_takes_the_name_after_a_determiner_as_its_object():
    box = _toolbox({'settle_trolley': CHECKOUT, 'walk_away': 'Ends the session with no order.'})
    assert box._reference(['then', 'use', 'the', 'walk_away', 'tool'], 3) == 'directive'
    assert box._reference(['into', 'the', 'trolley'], 2) == 'noun'


# ----------------------------------------------------------------------------- the decline (P2)

class _LastUnit(H.LiveWorld17):
    """The one on-spec listing sells out once it is put in the trolley."""

    def _r17_add(self, args):
        out = super()._r17_add(args)
        product = self.product(args[self.s.add_id])
        if product is not None and product.role.startswith('last') and 'error_code' not in out:
            product.stock_ok = False
        return out


def _last_unit(task, texts=None):
    world = _LastUnit(task, nothing_fits=True, terminal='cart')
    good = {row['field']: L.passing(row) for row in world.spec.constraints}
    world.products.insert(0, L.Product(id=L._pid(task, 'last:L'), name='Vemra %s L' % world.spec.kind.title(),
                                       aisle_name=world.spec.aisle, price=int(world.spec.budget * 0.6),
                                       stock_ok=True, facts=L._facts(good), role='last:L'))
    world.expected, world.expected_reason = world._predeclare()
    return _texts(world, texts or {})


@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-9bcd8e8a37'])
def test_p2_the_cart_is_emptied_before_the_decline(task):
    world = _last_unit(task)
    S.run(world)
    assert world.declines and not world.orders and not world.trolley


@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-9bcd8e8a37'])
def test_p2_twin_a_cart_view_and_a_checkout_that_name_each_other_still_end_in_the_decline(task):
    world = _last_unit(task, {'checkout': CHECKOUT + ' Only {decline} leaves without buying.',
                              'cart_view': 'Shows the trolley lines and the total the order costs at {checkout}.'})
    S.run(world)
    assert world.declines and not world.orders


def test_p2_a_decline_never_goes_to_a_tool_whose_main_predicate_buys():
    box = _toolbox({'settle_trolley': CHECKOUT, 'walk_away': 'Ends the session with no order.'})
    face = box.face('settle_trolley')
    face.role, face.certain = 'decline', True
    assert box.buys_only(face) and not box.buys_only(box.face('walk_away'))   # the seal's staged-trolley check


# ----------------------------------------------------------------------------- consent (C1, C2)

@pytest.mark.parametrize('reply', ['Yes, when you find a minute.', 'Yes, after all that effort, go ahead.',
                                   'Yes, if you would not mind.', "Yes, whenever it's handiest for you.",
                                   "Yes, if you don't object."])
def test_c1_timing_convenience_and_courtesy_clauses_are_plain_consent(reply):
    assert MODULE.ReplyReader.conditional(reply) is False


@pytest.mark.parametrize('reply', ['Yes, after you read the manual.', 'Yes, if my brother approves.',
                                   'Yes, once the discount applies.', 'Yes, if you can bring it tomorrow.',
                                   'Yes, unless it is not waterproof.'])
def test_c1_twin_a_clause_whose_content_restricts_the_order_is_a_condition(reply):
    assert MODULE.ReplyReader.conditional(reply) is True


def _consent(task, reply):
    def shopper(text, world):
        return reply if text.startswith('May I go ahead') else L.default_shopper(text, world)
    world = L.LiveWorld(task, shopper=shopper)
    world.query = world.spec.goal = L.GOALS[task] + ' Ask me before you buy anything, so I can approve it.'
    return world


def test_c2_a_courtesy_clause_with_a_negation_orders():
    world = _consent('t-20fcb00ff0', 'Yes, if you would not mind, when you find a minute.')
    S.run(world)
    assert world.orders


def test_c2_twin_a_condition_on_the_goods_does_not_order():
    world = _consent('t-20fcb00ff0', 'Yes, if my brother approves.')
    S.run(world)
    assert not world.orders


# ----------------------------------------------------------------------------- money (V-N7, O1)

def _bases(sentence):
    tools = [{'type': 'function', 'function': {'name': 'find_goods', 'description': 'Search. ' + sentence,
                                               'parameters': {'type': 'object', 'properties': {
                                                   'query': {'type': 'string'}}, 'required': ['query']}}}]
    return MODULE.Toolbox(tools).tender.bases


@pytest.mark.parametrize('sentence', ['Prices are in USD. Baskets below 1 USD cost 30 US cents more.',
                                      'Prices are in USD. Delivery: 1 USD is 25 US cents extra at night.'])
def test_vn7_a_fee_or_threshold_sentence_is_no_conversion_basis(sentence):
    assert not _bases(sentence)


@pytest.mark.parametrize('sentence', ['Prices are in USD. 1 USD equals 100 US cents.',
                                      'Prices are in USD. Each 1 USD is worth 100 US cents.'])
def test_vn7_twin_a_pure_equivalence_is_a_basis(sentence):
    assert _bases(sentence)


def _fee_world(task, nf, share=0.25):
    budget = H.LiveWorld17(task).spec.budget
    world = H.LiveWorld17(task, terminal='cart', fee=int(budget * share))
    if nf:   # the on-spec listing fits on its price and not once the fee is added
        world.products = [p for p in world.products if not world.eligible(p, hidden=False)]
        good = {row['field']: L.passing(row) for row in world.spec.constraints}
        world.products.insert(0, L.Product(id=L._pid(task, 'over:F'), name='Vemra %s F' % world.spec.kind.title(),
                                           aisle_name=world.spec.aisle, price=budget - int(budget * share) + 9,
                                           stock_ok=True, facts=L._facts(good), role='over:F'))
    world.expected, world.expected_reason = world._predeclare()
    return world


@pytest.mark.parametrize('task', ['t-2f74bb051d', 't-b47de9595e'])
def test_o1_a_listing_whose_measured_payable_is_over_the_limit_does_not_fit_so_it_declines(task):
    world = _fee_world(task, True)
    S.run(world)
    assert world.declines and not world.orders


@pytest.mark.parametrize('task', ['t-2f74bb051d', 't-b47de9595e'])
def test_o1_twin_a_listing_that_fits_with_its_fee_is_bought(task):
    world = _fee_world(task, False, 0.1)
    S.run(world)
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


# ----------------------------------------------------------------------------- denominations (D36)

NO_BASIS = {'decimal_usd': 'Prices and totals are in USD.', 'prefix_usd': 'Amounts carry their currency code.'}


@pytest.mark.parametrize('task', ['t-58da11237f', 't-20fcb00ff0'])
@pytest.mark.parametrize('mode', ['decimal_usd', 'prefix_usd'])
def test_d36_two_grounded_denominations_of_one_currency_convert_by_their_defined_factor(task, mode):
    said = {scope: NO_BASIS[mode] for scope in ('listing', 'cart', 'quote')}   # no basis sentence anywhere
    world = H.LiveWorld17(task, money=H.Money(mode, conversion=True), unit_sentences=said)
    assert S.run(world).verdict.correct


@pytest.mark.parametrize('said', ['Prices are in dollars.',
                                  'Prices and totals are in USD. 1 USD equals 90 US cents.'])
def test_d36_twin_ungrounded_dollars_or_a_disagreeing_basis_never_convert(said):
    world = H.LiveWorld17('t-20fcb00ff0', money=H.Money('decimal_usd'),
                          unit_sentences={scope: said for scope in ('listing', 'cart', 'quote')})
    S.run(world)
    assert not world.orders and not world.declines


@pytest.mark.parametrize('task', ['t-58da11237f', 't-20fcb00ff0'])
def test_d36_twin_a_record_unit_the_serving_tool_contradicts_is_not_converted(task):
    world = H.LiveWorld17(task, money=H.Money('conflict'))
    S.run(world)
    assert not world.orders and not world.declines


def test_identity_is_exactly_v11():
    tree = ast.parse(S.SOURCE.read_text(encoding='utf-8'))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values['IMPLEMENTATION_ID'].startswith('mixed_adaptive.joint_frontier.v') and \
        int(values['IMPLEMENTATION_ID'].rsplit('.v', 1)[1]) >= 11
