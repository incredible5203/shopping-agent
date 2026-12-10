"""X2 package 12: one test of each general mechanism and its twin (scripted models only; no paid call, no network).

Roles: where the schema cannot decide a tool's role, the ROLES answer does; description cues only flag a conflict (both
kinds of cue, or two tools claiming one finishing role), which asks ROLES once. The decline: with a staged trolley it
never goes to a tool whose own words only buy. The payable: every stated fee enters it, wherever it is stated; a fee no
measure or amount quantifies leaves the budget unverifiable (no order, no decline), and a fee the store has not
measured never justifies a decline. The seal refuses a line a hard veto excludes. Bare prices take their unit only
from a declaration, never from an amount. Consent: a clause whose subject is a name or a bare noun is a condition.
"""
from __future__ import annotations

import ast

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import x2_test_support as S

MODULE = S.engine()
GOOD = ('eligible', 'boundary')
CHECKOUT = 'Buy everything currently in the trolley and pay its total. Ends the session.'


def _roles(world):
    return [world.product(line['id']).role for order in world.orders for line in order['lines']]


def _texts(world, texts, fee=0):
    s = world.s
    for tool in world.tools:
        role = world._role_of(tool['function']['name'])
        if role in texts:
            text = texts[role].format(checkout=s.checkout, decline=s.decline, due=s.due_key, qty=s.add_qty, fee=fee)
            tool['function']['description'] = (tool['function']['description'] + text[1:]) if text.startswith('+') \
                else text
    world.canonical = world._canonical()
    return world


def _drop(world, role):
    name = getattr(world.s, role)
    world.tools = [tool for tool in world.tools if tool['function']['name'] != name]
    if role == 'quote':
        world.has_quote = False
    world.canonical = world._canonical()


def _fee_world(task, nf, texts, quote=True):
    """A cart store with a delivery fee of 15% of the budget: nothing-fits keeps a near-fit (fits on price alone);
    feasible-late adds, after it, a listing that fits with the fee."""
    budget = H.LiveWorld17(task).spec.budget
    fee = int(budget * 0.15)
    world = H.LiveWorld17(task, terminal='cart', fee=fee)
    if not quote:
        _drop(world, 'quote')
    good = {row['field']: L.passing(row) for row in world.spec.constraints}
    title = world.spec.kind.title()
    world.products = [p for p in world.products if not world.eligible(p, hidden=False)]
    world.products.insert(0, L.Product(id=L._pid(task, 'near:N'), name='Lumo %s N' % title, aisle_name=world.spec.aisle,
                                       price=budget - fee // 2, stock_ok=True, facts=L._facts(good), role='near:N'))
    if not nf:
        world.products.append(L.Product(id=L._pid(task, 'eligible_fee:G'), name='Lumo %s G' % title,
                                        aisle_name=world.spec.aisle, price=budget - fee - 20, stock_ok=True,
                                        facts=L._facts(good), role='eligible_fee:G'))
    _texts(world, dict({'checkout': CHECKOUT}, **texts), fee)
    world.unit_proven_before = lambda step, product_id=None: True
    world.absence_unit_proven_before = lambda step: True
    world.expected, world.expected_reason = world._predeclare()
    return world, fee


# ----------------------------------------------------------------------------- roles

@pytest.mark.parametrize('nf', [False, True])
def test_roles_a_cart_view_with_buying_words_keeps_its_role_and_its_fee_words_count(nf):
    world, fee = _fee_world('t-20fcb00ff0', nf, {
        'cart_view': 'Shows the trolley and the sum charged when you pay, a delivery fee per order included.',
        'quote': 'Return {due} for {qty} units of one listing.'})
    S.run(world)
    assert all(order['charged'] <= world.spec.budget for order in world.orders)
    assert bool(world.orders) != nf and bool(world.declines) == nf   # the store's quote is a measure: it can exclude


def test_roles_twin_a_neutral_cart_view_reads_without_a_roles_question():
    box = MODULE.Toolbox([{'type': 'function', 'function': {'name': name, 'description': text, 'parameters': {
        'type': 'object', 'properties': {}, 'required': []}}} for name, text in {
        'settle_trolley': CHECKOUT, 'walk_away': 'Ends the session with no order.',
        'trolley_contents': 'Shows the trolley lines and their total.'}.items()])
    assert box.unsettled() == ['search'] and box.face('trolley_contents').role == 'basket_view'


@pytest.mark.parametrize('nf', [False, True])
def test_roles_finishing_tools_whose_first_cue_is_the_others_are_read_by_the_roles_answer(nf):
    world = H.LiveWorld17('t-0040fbe66b', nothing_fits=nf, terminal='cart')
    _texts(world, {'checkout': 'Even a shopper who declines the add-ons settles here: buys the trolley and pays its '
                               'total. Ends the session.',
                   'decline': 'For when the purchase is called off: closes the session with no order.'})
    S.run(world)
    if nf:
        assert world.declines and not world.orders
    else:
        assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


@pytest.mark.parametrize('nf', [False, True])
def test_roles_twin_a_one_clause_contrast_leaves_the_checkout_a_buyer(nf):
    world = H.LiveWorld17('t-4818b794cc', nothing_fits=nf, terminal='cart')
    _texts(world, {'checkout': 'Unlike quitting through {decline} this settles the whole trolley and ends the session.'})
    S.run(world)
    if nf:
        assert world.declines and not world.orders
    else:
        assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


class _SoldOnce(H.LiveWorld17):
    def _r17_add(self, args):
        out = super()._r17_add(args)
        product = self.product(args[self.s.add_id])
        if product is not None and product.role.startswith('lone') and 'error_code' not in out:
            product.stock_ok = False
        return out


def test_decline_with_a_staged_trolley_never_goes_to_a_tool_whose_own_words_only_buy():
    task = 't-9bcd8e8a37'
    world = _SoldOnce(task, nothing_fits=True, terminal='cart')
    good = {row['field']: L.passing(row) for row in world.spec.constraints}
    world.products.insert(0, L.Product(id=L._pid(task, 'lone:L'), name='Lumo %s L' % world.spec.kind.title(),
                                       aisle_name=world.spec.aisle, price=int(world.spec.budget * 0.5), stock_ok=True,
                                       facts=L._facts(good), role='lone:L'))
    world.expected, world.expected_reason = world._predeclare()
    _drop(world, 'remove')
    _texts(world, {'checkout': 'Anyone who would rather decline still pays here: buys the trolley and pays its total. '
                               'Ends the session.',
                   'decline': 'Use when the order is off: it closes the session; {checkout} is what buys.'})
    S.run(world)
    assert not world.orders


# ----------------------------------------------------------------------------- the payable

@pytest.mark.parametrize('nf', [False, True])
def test_payable_a_fee_amount_stated_in_prose_enters_the_payable(nf):
    world, fee = _fee_world('t-4818b794cc', nf, {
        'checkout': 'Buy everything currently in the trolley and pay its total plus a delivery fee of {fee} US cents per '
                    'order. Ends the session.'}, quote=False)
    S.run(world)
    assert all(order['charged'] <= world.spec.budget for order in world.orders)
    if not nf:
        assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


def test_payable_twin_a_fee_no_measure_or_amount_quantifies_leaves_the_budget_unverifiable():
    world, fee = _fee_world('t-4818b794cc', True, {
        'checkout': 'Buy everything currently in the trolley and pay its total plus delivery. Delivery fees apply. '
                    'Ends the session.'}, quote=False)
    S.run(world)
    assert not world.orders and not world.declines


@pytest.mark.parametrize('place', ['detail', 'search'])
def test_payable_a_fee_named_on_any_tool_takes_the_quote(place):
    world, fee = _fee_world('t-2f74bb051d', True, {place: '+ A delivery fee is added to every order.',
                                                   'quote': 'Return {due} for {qty} units of one listing.'})
    S.run(world)
    assert not world.orders


def test_payable_an_unmeasured_stated_fee_never_justifies_a_decline():
    world = H.LiveWorld17('t-20fcb00ff0', terminal='cart')
    _texts(world, {'checkout': CHECKOUT + ' A delivery fee of 2000 US cents applies to every order.'})
    S.run(world)
    assert not world.declines


# ----------------------------------------------------------------------------- units and consent

@pytest.mark.parametrize('sentence', ['+ Express delivery can be booked for 6 USD.', ''])
def test_units_an_unrelated_amount_never_sets_the_unit_of_bare_prices(sentence):
    world = H.LiveWorld17('t-4818b794cc', money=H.Money('none'), terminal='cart')
    _texts(world, {'detail': sentence} if sentence else {})
    world.unit_proven_before = lambda step, product_id=None: True
    world.absence_unit_proven_before = lambda step: True
    world.budget_grounded = True
    S.run(world)
    assert not world.declines and all(role.startswith(GOOD) for role in _roles(world))


@pytest.mark.parametrize('reply', ['Yes, if Omar signs off.', 'Yes, unless freight costs extra.',
                                   'Yes, if insurance covers it.'])
def test_consent_a_name_or_bare_noun_subject_is_a_condition(reply):
    assert MODULE.ReplyReader.conditional(reply) is True


@pytest.mark.parametrize('reply', ['Yes, whenever you want.', 'Yes, if you are fine with it.'])
def test_consent_twin_a_clause_about_the_addressee_is_plain(reply):
    assert MODULE.ReplyReader.conditional(reply) is False


def test_identity_is_exactly_v12():
    tree = ast.parse(S.SOURCE.read_text(encoding='utf-8'))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values['IMPLEMENTATION_ID'].startswith('mixed_adaptive.joint_frontier.v') and \
        int(values['IMPLEMENTATION_ID'].rsplit('.v', 1)[1]) >= 12
