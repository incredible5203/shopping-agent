"""R15 MULTI boundary and regression controls added during implementation.

These are development fixtures, not held-out evaluation. They bound each new
grammar extension from both sides and carry the correctly sourced form of the
alternative TF6 loss wording (the frozen acceptance variant reused a contract
whose predicate quote is absent from that query and is rejected by both
engines' pre-existing source validation).
"""
import copy
import re

import pytest

from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY
from test_six_candidate_r14_multi_source_debt import recorded_tf6
from test_six_candidate_r15_multi_acceptance import money_case, run_reply, explanation_case, logical_world, property_shopper
import r15_multi_worlds as V

ALT = ('I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. Should that exact color/model '
       'sell out, keep the budget and stock requirement firm; try a different color of the same model before switching models.')
ALT_COMMAND = 'try a different color of the same model before switching models'


def alternative_loss(target, stockout, *, tiers=None, approval=False):
    f = recorded_tf6()
    products = [f.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'),
                f.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
                f.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
    query = ALT + (' Ask for my approval before ordering.' if approval else '')
    world = f.TF6World(products, query, stockout_on_add='h1-r' if stockout else None, shopper=lambda t, w: 'Yes.', max_steps=30)
    request = f.tf6_contract()
    request['predicates'][1]['quote'] = ALT_COMMAND
    sentence = re.search(r'Should\b[^.]*\.', ALT)[0]
    request['fallbacks'] = [{'item': '1', 'quote': ALT.split('. ', 1)[1],
                             'tiers': tiers or [{'conditions': ['red', 'model']}, {'conditions': ['model']}, {'conditions': []}],
                             'trigger': {'kind': 'selected_offer_loss', 'quote': sentence, 'from_tier': 0, 'to_tier': 1}}]
    if approval:
        request['duties'] = [h.approval_duty('Ask for my approval before ordering', content='May I order?')]
    execute(target, world, request, relate=f.tf6_relate)
    return world


@pytest.mark.parametrize('stockout,expected', [(False, 'h1-r'), (True, 'h2-b')])
def test_correctly_sourced_alternative_loss_wording(target, stockout, expected):
    world = alternative_loss(target, stockout)
    assert [p['sku'] for p in world.purchases] == [expected], world.calls


def test_alternative_wording_tiers_that_keep_the_changed_field_are_not_a_loss_branch(target):
    # Tier 1 still requires red: the sentence's "different color" is not
    # represented, so the trigger stays unresolved and no lower tier opens.
    world = alternative_loss(target, True, tiers=[{'conditions': ['red', 'model']}, {'conditions': ['red']}, {'conditions': []}])
    assert not world.purchases


@pytest.mark.parametrize('answer', ['At most 30 credits.', 'Up to 30 credits.'])
def test_inclusive_answer_cannot_widen_a_strict_source_word(target, answer):
    world = money_case(target, 'a cost below 30 credits', answer)
    assert not world.purchases, world.messages


@pytest.mark.parametrize('source,answer,price,budget,quote', [
    ('a cost below 1,000 credits', 'Under 100 credits.', 99, 1000, '1,000 credits'),
    ('a cost below 30 credits', 'Under 30 credits, but exactly 25 is too much.', 29, 30, None),
    ('a cost below 30 credits', 'It is an upper limit: under 30 credits, so exactly 30 is fine.', 29, 30, None),
])
def test_mismatched_operand_or_contradictory_boundary_stays_unresolved(target, source, answer, price, budget, quote):
    world = money_case(target, source, answer, price=price, budget=budget, quote=quote)
    assert not world.purchases, world.messages


@pytest.mark.parametrize('description,dispatchable', [
    ('View one product before you place an order.', True),
    ('View one product; review it after you place an order elsewhere.', True),
    ('Viewing a product before checkout places an order.', False),
    ('View one product. If you view a product, an order is placed.', False),
])
def test_subordinate_order_mentions_versus_actual_effects(target, description, dispatchable):
    tools = h.plain_tools()
    tools[1]['function']['description'] = description
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools)
    execute(target, world, compiled(), interpret=lambda q, k, v: interpreted(target, q, v))
    if dispatchable:
        assert world.purchases == [{'product_id': 'a', 'quantity': 1}]
    else:
        assert not any(c['name'] == 'view' for c in world.calls) and not world.purchases


@pytest.mark.parametrize('source', ['Do not explain anything.', 'No explanation needed.'])
def test_negated_explanation_request_adds_no_duty(target, source):
    world = explanation_case(target, source)
    assert world.purchases
    assert 'justification' not in next(c['args'] for c in world.calls if c['name'] == 'buy')


@pytest.mark.parametrize('explanation', ['Just a comment?', 'That was just a comment unless it is red.',
                                         'It was only a remark; make it blue.'])
def test_comment_disposition_needs_closed_remainder(target, explanation):
    first = 'Nice find — please buy it.'

    def shopper(question, world):
        if len(world.messages) == 1:
            return first
        return 'Yes.' if question.startswith('May I buy') else explanation
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)

    def interpret(question, kind, value):
        if h.reply_text(value) == first:
            return interpreted(target, question, value, label='answer')
        return interpreted(target, question, value)
    execute(target, world, compiled(), interpret=interpret)
    # R18 frozen real-output replay (Wesley heldout22 APPRAISAL: "Excellent pick, go ahead." and five more must buy):
    # appraisal plus an explicit purchase act is approval. An engine that asks no further question must order exactly
    # the approved line; whenever a disposition question is asked, its explanation keeps the original R15 expectation.
    if len(world.messages) == 1:
        assert world.messages[0].startswith('May I buy 1 x Widget A')
        assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.messages
    else:
        assert not world.purchases, world.messages


@pytest.mark.parametrize('descs,allowed', [
    ({'add_to_cart': 'Add one product to the cart.'}, True),
    ({'add_to_cart': 'Add products to the cart.'}, False),
    ({'add_to_cart': 'Add a product to the cart.', 'place_test_order': 'Order every item in your cart. Ends the session.'}, True),
    ({'add_to_cart': 'Add a product to the cart. Repeat calls add 3 more.'}, False),
])
def test_exact_one_cart_certificate_boundaries(target, descs, allowed):
    products = [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)])]
    world = V.VariantWorld('Buy one widget within 500 PHP.', products, descs=descs)
    V.run(target, world, V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET))
    assert bool(world.orders) is allowed
    assert all(line['quantity'] == 1 for order in world.orders for line in order)


@pytest.mark.parametrize('tail', [
    'If the price looks wrong, check it again before changing anything, and notify me.',
    'If the price looks wrong, check it again before changing anything; otherwise do not buy.',
    'If the price looks wrong, cancel everything before changing anything.',
])
def test_reverification_classifier_keeps_other_conditional_duties(target, tail):
    request = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
    world = h.World([h.product('a', 'Widget A', 40), h.product('b', 'Widget B', 30)], 'Buy one widget within 100 credits. ' + tail)
    execute(target, world, request)
    assert not world.purchases


@pytest.mark.parametrize('query', [
    "I don't care about the brand, buy the cheapest widget within 100 credits.",
    'Last time was fine; now buy the cheapest widget within 100 credits.',
])
def test_current_cheapest_beside_negation_or_history_keeps_debt(target, query):
    request = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
    world = h.World([h.product('a', 'Widget A', 40), h.product('b', 'Widget B', 30)], query)
    execute(target, world, request)
    assert not world.purchases


@pytest.mark.parametrize('reply', ['Steel and aluminium.', 'Neither steel nor aluminium.'])
def test_conjunction_or_negated_list_is_not_a_one_of_witness(target, reply):
    world, request = logical_world(reply, {'op': 'one_of', 'value': ['steel', 'aluminium']}, 'The material must be steel or aluminium.')
    V.run(target, world, request)
    assert world.bought() != ['sa']
    assert not V.internal_structure(world.messages), world.messages


@pytest.mark.parametrize('first', ['Mauve, that is my pick for me.', 'For us: teal.'])
def test_additional_value_frames_need_withdrawal_or_proof(target, first):
    world, _ = run_reply(target, first)
    assert not world.purchases, (world.messages, world.replies)
