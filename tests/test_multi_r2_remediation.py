"""Paired actual-entrypoint contracts for the second six-candidate repairs."""
import copy
import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'notes/review-evidence/wesley-probes/round7-5447b8e/multi'))
import h7 as h
import q04_before_cart as cart
import q07_pareto as pareto
import q12_end_to_end as end


@pytest.fixture(params=['agent.py', 'alternate.py'])
def target(request):
    name = request.param
    if os.getenv('ORO_PARITY_ARTIFACTS') == '1':
        return ROOT / 'miners/02_multi_optimizer' / ('agent.py' if name == 'agent.py' else 'agent_v1.py')
    return ROOT / 'implementations/multi_optimizer' / name


QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying.'


def contract():
    return h.contract(items=[h.item('1', 'widget')],
        budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
        duties=[h.approval_duty('Ask for my approval before buying')])


def execute(target, world, compiled, **kw):
    result = h.run(target, world, compiled, fake_clock=True, watchdog=10, **kw)
    assert not result.hung and result.error is None
    assert len(world.calls) <= world.max_steps
    assert sum(p['model'] == h.SONNET for p in result.proxy.requests) <= 2
    return result


@pytest.mark.parametrize('reply', ["Yes, that's exactly what I need.",
    'Yes! I really need a new widget.', 'Yes, go ahead. I have to say it looks great.',
    "Yes please, if it's still in stock.", "Yes, as long as it's under 40 credits."])
def test_neutral_or_proved_consent_finishes_without_withdrawal(target, reply):
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=lambda t, w: reply)
    execute(target, world, contract())
    assert world.purchases
    assert not any('withdraw' in text.lower() for text in world.messages)


@pytest.mark.parametrize('statement', ["Yes, just make sure it's blue.",
    "Yes, assuming it's blue.", 'Yes, go ahead; it should be blue though.',
    'Yes. Delivery this week is required.'])
def test_omitted_real_condition_cannot_be_erased_by_yes(target, statement):
    answers = iter([statement, 'Yes.', 'Yes.', 'Yes.'])
    world = h.World([h.product('a', 'Widget A', 30, colour='red')], QUERY,
        shopper=lambda t, w: next(answers, 'Yes.'))
    execute(target, world, contract(), interpret=h.interpreter({statement: ('yes', [])}))
    assert not world.purchases


@pytest.mark.parametrize('persona', ['terse', 'natural'])
def test_restated_existing_property_preserves_message_reserve(target, persona):
    world = end.s160_world(True, end.BASE, end.s160_shopper(persona))
    execute(target, world, end.s160_contract(False), relate=end.s160_relate,
            interpret=end.s160_interp(persona))
    assert world.purchases and world.purchases[0]['product_id'] in {'c2', 'c6'}
    assert len(world.messages) <= 3


@pytest.mark.parametrize('tail', ['', '. Delivery this week is required.', ' and it must arrive this week.'])
def test_property_whole_quote_only_covers_its_committed_value(target, tail):
    actual = 'It must be red' + tail
    world = h.World([h.product('a', 'Widget A', 30, colour='red'), h.product('b', 'Widget B', 40, colour='blue')],
        QUERY, shopper=lambda t, w: 'Yes.' if t.lower().startswith('may i buy') else actual)
    def interpret(q, kind, reply):
        if kind != 'preference':
            return h.interpreter()(q, kind, reply)
        return {'reply': {'answer': 'unknown', 'quote': h.reply_text(reply)}, 'revisions': [], 'unresolved': [],
            'clarification': {'status': 'answered', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': actual}}
    execute(target, world, contract(), interpret=interpret)
    assert bool(world.purchases) is (not tail)


@pytest.mark.parametrize('word,allowed', [('under', False), ('below', False), ('less than', False), ('up to', True), ('within', True), ('at most', True), ('no more than', True)])
def test_initial_bound_operator_is_grounded(target, word, allowed):
    world = h.World([h.product('a', 'Widget A', 50)], f'Buy one widget {word} 50 credits.')
    compiled = h.contract(items=[h.item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': f'{word} 50 credits'})
    execute(target, world, compiled)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('duty', [None, 'before_cart'])
def test_final_cart_cost_measurement_advances_to_better_basket(target, duty):
    compiled = cart.cart_contract(cart.LOWEST)
    query = cart.Q
    if duty is None:
        compiled['duties'] = []
        query = query.replace(' Ask me before adding anything to the cart.', '')
    world = cart.CartWorld(cart.PRODUCTS, query, max_steps=64, shopper=cart.yes_shopper())
    execute(target, world, compiled)
    assert world.order and world.order[0]['product_id'] == 'b'
    assert cart.check_order(world) == [] if duty else True
    assert len(world.calls) < 40


def test_partial_pareto_vector_that_cannot_dominate_is_not_blocking(target):
    products = pareto.BASE + [pareto.mon('m5', None, 24, 13000)]
    query = 'Buy one monitor within 20000 credits; ' + pareto.PARETO['quote'] + '.'
    world = h.World(products, query, exhaustive=True)
    compiled = h.contract(items=[h.item('1', 'monitor')], budget={'value': 20000, 'unit': 'credits', 'quote': '20000 credits'}, objective=pareto.PARETO, exhaustive=True)
    execute(target, world, compiled)
    assert world.purchases and world.purchases[0]['product_id'] in {'m1', 'm2', 'm3'}


@pytest.mark.parametrize('bad', [{'reply': 'yes', 'revisions': [], 'unresolved': []}, {'reply': {'answer': 'yes', 'quote': 'Yes.'}, 'revisions': [None], 'unresolved': []}])
def test_one_malformed_interpretation_can_be_repaired(target, bad):
    calls = [0]
    def interp(q, kind, reply):
        calls[0] += 1
        return copy.deepcopy(bad) if calls[0] == 1 else {'reply': {'answer': 'yes', 'quote': h.reply_text(reply)}, 'revisions': [], 'unresolved': []}
    world = h.World([h.product('a', 'Widget A', 30)], QUERY)
    execute(target, world, contract(), interpret=interp)
    assert world.purchases


def test_task_scope_reminder_cannot_withdraw_a_real_delivery_condition(target):
    actual = 'Yes, but it must arrive Friday.'
    answers = iter([actual, 'Yes, that was just a reminder.', 'Yes.', 'Yes.'])
    world = h.World([h.product('a', 'Widget A', 30)], QUERY,
        shopper=lambda t, w: next(answers, 'Yes.'))
    execute(target, world, contract(), interpret=h.interpreter({actual: ('yes', [])}))
    assert not world.purchases
    assert not any('only my execution' in text or 'only to how I carry' in text for text in world.messages)


@pytest.mark.parametrize('statement', ['Make the budget 90 credits. Just make sure it arrives Friday.',
    'Make the budget 90 credits, assuming it arrives Friday.',
    'Make the budget 90 credits. It should arrive Friday.'])
def test_declared_refusal_event_keeps_omitted_requirement(target, statement):
    description = 'Buy products. A refusal places no order and returns refusal. shopper contains shopper instructions including revisions.'
    world = h.World([h.product('a', 'Widget A', 30), h.product('b', 'Widget B', 40)], QUERY)
    world.tools[3]['function']['description'] = description
    failed = [False]
    def hook(w, name, args):
        if name == 'buy' and not failed[0]:
            failed[0] = True
            w.products[0]['in_stock'] = False
            return {'refusal': 'Unavailable.', 'shopper': statement}
        return None
    world.on_call = hook
    compiled = contract()
    next(a for a in compiled['actions'] if a['role'] == 'purchase')['result_contract'] = {
        'quote': description, 'refusal_path': ['refusal'], 'shopper_path': ['shopper']}
    def interp(q, kind, reply):
        answer = h.interpreter()(q, kind, reply)
        if kind == 'event':
            answer['revisions'] = [{'op': 'replace', 'target': 'budget', 'explicit': True,
                'new_value': {'value': 90, 'unit': 'credits'}, 'quote': statement}]
        return answer
    execute(target, world, compiled, interpret=interp)
    assert failed[0] and len(world.purchases) == 1 and not world.finished


def test_no_cross_cart_validity_stops_without_a_measurement_cycle(target):
    compiled = cart.cart_contract(cart.LOWEST)
    compiled['duties'] = []
    world = cart.CartWorld(cart.PRODUCTS, cart.Q, max_steps=64, shopper=cart.yes_shopper())
    description = cart.READ_DESC.split(' Quotes remain')[0]
    next(t for t in world.tools if t['function']['name'] == 'read_cart')['function']['description'] = description
    next(a for a in compiled['actions'] if a['role'] == 'cart_view')['payable']['description_quote'] = description
    result = execute(target, world, compiled)
    assert not world.purchases and len(world.calls) < 30
    assert any(e['event'] == 'cost_comparison_unresolved' for e in result.events)


def test_cart_change_qualification_prevents_historical_quote_reuse(target):
    compiled = cart.cart_contract(cart.LOWEST)
    compiled['duties'] = []
    world = cart.CartWorld(cart.PRODUCTS, cart.Q, max_steps=64, shopper=cart.yes_shopper())
    description = cart.READ_DESC + ' Cart changes invalidate previous quotes.'
    next(t for t in world.tools if t['function']['name'] == 'read_cart')['function']['description'] = description
    next(a for a in compiled['actions'] if a['role'] == 'cart_view')['payable']['description_quote'] = description
    result = execute(target, world, compiled)
    assert not world.purchases and len(world.calls) < 30
    assert any(e['event'] == 'cost_comparison_unresolved' for e in result.events)


def test_quote_expiring_on_its_read_step_cannot_authorize_the_next_action(target):
    compiled = cart.cart_contract(cart.LOWEST)
    compiled['duties'] = []
    world = cart.CartWorld(cart.PRODUCTS[:1], cart.Q, max_steps=32, shopper=cart.yes_shopper())
    original = world.on_call
    def immediate_expiry(w, name, args):
        value = original(w, name, args)
        if name == 'read_cart':
            value['valid_through_step'] = len(w.calls)
        return value
    world.on_call = immediate_expiry
    execute(target, world, compiled)
    assert not world.purchases


@pytest.mark.parametrize('style', ['repeat value, "isn\'t"', 'pronoun'])
def test_scoped_contraction_and_pronoun_answers_keep_atomic_polarity(target, style):
    import q03_fact_answers as facts
    compiled = h.contract(items=[h.item('1', 'widget')], predicates=[{**facts.PRED, 'op': 'ne', 'quote': 'not plastic'}], budget=facts.BUDGET)
    world = h.World(facts.P, facts.Q, shopper=facts.truthful(style))
    execute(target, world, compiled, relate=h.relate_member_only, interpret=facts.interp)
    assert world.purchases and world.purchases[0]['product_id'] == 'b'


@pytest.mark.parametrize('bad', [{'meanings': None, 'values': [], 'bindings': []}, {'meanings': [], 'values': 'bad', 'bindings': []}])
def test_malformed_listing_has_one_bounded_typed_repair(target, bad):
    count = [0]
    def relate(context, world):
        count[0] += 1
        return bad if count[0] == 1 else h.relate_title(context, world)
    world = h.World([h.product('a', 'Widget A', 30)], QUERY)
    execute(target, world, contract(), relate=relate)
    assert world.purchases


def test_observed_question_hint_beats_alphabetical_tie_and_metadata(target):
    world = h.World([h.product('a', 'Widget A', 30, alpha='A', zeta='Z', product_id='a'),
        h.product('b', 'Widget B', 40, alpha='B', zeta='Y', product_id='b')],
        QUERY + ' I may have a preference about zeta.', shopper=lambda t, w: 'Yes.' if t.lower().startswith('may i buy') else 'No preference.')
    execute(target, world, contract())
    assert 'zeta' in world.messages[0] and 'product_id' not in world.messages[0]
    assert world.purchases


@pytest.mark.parametrize('extra', ['; steel is not acceptable.', '; steel is unacceptable.'])
def test_valid_atomic_fact_cannot_own_an_acceptability_exclusion(target, extra):
    import q03_fact_answers as facts
    compiled = h.contract(items=[h.item('1', 'widget')], predicates=[{**facts.PRED, 'op': 'ne', 'quote': 'not plastic'}], budget=facts.BUDGET)
    actual = "Yes, steel isn't plastic" + extra
    world = h.World([h.product('a', 'Widget A', 30, material='steel')], facts.Q,
        shopper=lambda t, w: actual)
    execute(target, world, compiled, relate=h.relate_member_only,
        interpret=h.interpreter({actual: ('yes', [])}))
    assert not world.purchases


def test_one_scoped_fact_rephrase_can_resolve_neutral_uncertainty(target):
    import q03_fact_answers as facts
    compiled = h.contract(items=[h.item('1', 'widget')], predicates=[{**facts.PRED, 'op': 'ne', 'quote': 'not plastic'}], budget=facts.BUDGET)
    answers = iter(['I am not sure what you mean.', "Yes, steel isn't plastic."])
    world = h.World([h.product('a', 'Widget A', 30, material='steel')], facts.Q,
        shopper=lambda t, w: next(answers, 'Yes.'))
    execute(target, world, compiled, relate=h.relate_member_only,
        interpret=h.interpreter({'I am not sure what you mean.': ('unknown', [])}))
    assert world.purchases and len(world.messages) == 2


@pytest.mark.parametrize('shape', ['not', 'any', 'one_of'])
def test_positive_conditional_is_not_entailed_by_a_negated_or_optional_atom(target, shape):
    actual = 'Yes, only if it is red.'
    world = h.World([h.product('b', 'Widget B', 20, colour='blue'), h.product('r', 'Widget R', 30, colour='red')],
        QUERY + (' It must not be red.' if shape == 'not' else ' Either red or blue.'),
        shopper=lambda t, w: actual if t.lower().startswith('may i buy') else 'Yes.')
    compiled = contract()
    compiled['predicates'] = [{'key': 'red', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': 'red'}]
    tree = {'not': {'atom': 'red'}}
    if shape == 'any':
        compiled['predicates'].append({'key': 'blue', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'blue', 'unit': '', 'hard': True, 'quote': 'blue'})
        tree = {'any': [{'atom': 'red'}, {'atom': 'blue'}]}
    if shape == 'one_of':
        compiled['predicates'] = [{**compiled['predicates'][0], 'op': 'one_of', 'value': ['red', 'blue']}]
    else:
        compiled['eligibility_by_item'] = {'1': tree}
    execute(target, world, compiled, interpret=h.interpreter({actual: ('yes', [])}))
    assert not world.purchases


def test_another_items_red_rule_cannot_own_a_gadget_property_reply(target):
    actual = 'It must be red.'
    products = [h.product('w', 'Widget', 20, category='widget', colour='red'),
        h.product('g', 'Gadget', 30, category='gadget', colour='blue', finish='matte'),
        h.product('g2', 'Gadget 2', 40, category='gadget', colour='blue', finish='glossy')]
    world = h.World(products, 'Buy a red widget and a blue gadget within 100 credits.',
        tools=h.plain_tools(lines_buy=True), shopper=lambda t, w: actual)
    predicates = [{'key': 'red', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': 'red'},
        {'key': 'blue', 'item': '2', 'field': 'colour', 'op': 'eq', 'value': 'blue', 'unit': '', 'hard': True, 'quote': 'blue'}]
    compiled = h.contract(items=[h.item('1', 'widget'), h.item('2', 'gadget')], predicates=predicates,
        budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, lines_buy=True)
    execute(target, world, compiled, interpret=h.interpreter({actual: ('unknown', [])}, preference={actual: {'status': 'no_preference', 'quote': actual}}))
    assert world.messages and 'gadget' in world.messages[0].lower()
    assert not world.purchases


@pytest.mark.parametrize('representation', ['clarification', 'revision'])
def test_positive_property_source_cannot_cover_a_negated_decoded_requirement(target, representation):
    actual = 'It must be red.'
    world = h.World([h.product('a', 'Widget A', 30, colour='blue'),
        h.product('b', 'Widget B', 40, colour='red')], QUERY,
        shopper=lambda t, w: 'Yes.' if t.lower().startswith('may i buy') else actual)
    def interpret(q, kind, reply):
        if kind != 'preference':
            return h.interpreter()(q, kind, reply)
        answer = {'reply': {'answer': 'unknown', 'quote': actual}, 'revisions': [], 'unresolved': []}
        if representation == 'clarification':
            answer['clarification'] = {'status': 'answered', 'op': 'ne', 'value': 'red', 'unit': '', 'hard': True, 'quote': actual}
        else:
            answer['revisions'] = [{'op': 'add', 'target': 'predicate:new-colour', 'explicit': True,
                'new_value': {'item': '1', 'field': 'colour', 'op': 'ne', 'value': 'red', 'unit': '', 'hard': True}, 'quote': actual}]
        return answer
    execute(target, world, contract(), interpret=interpret)
    assert not world.purchases


def test_positive_approval_condition_cannot_be_covered_by_opposite_committed_atom(target):
    actual = 'Yes. It must be red.'
    answers = iter([actual, 'Yes.', 'Yes.'])
    world = h.World([h.product('a', 'Widget A', 30, colour='blue')], QUERY + ' It must be blue.',
        shopper=lambda t, w: next(answers, 'Yes.'))
    compiled = contract()
    compiled['predicates'] = [{'key': 'blue', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'blue', 'unit': '', 'hard': True, 'quote': 'blue'}]
    def interpret(q, kind, reply):
        answer = h.interpreter()(q, kind, reply)
        if h.reply_text(reply) == actual:
            answer['revisions'] = [{'op': 'add', 'target': 'predicate:not-red', 'explicit': True,
                'new_value': {'item': '1', 'field': 'colour', 'op': 'ne', 'value': 'red', 'unit': '', 'hard': True}, 'quote': actual}]
        return answer
    execute(target, world, compiled, interpret=interpret)
    assert not world.purchases


def test_explicit_sonnet_pin_reports_the_preserved_attempt_cap(target):
    # R18 plan section 6 D.2: a literal "Yes." needs no model call, so the pinned run would never reach a third
    # inference. The shopper approves in words the interpreter must read, which keeps the capped third call and its
    # reported reason reachable.
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=lambda text, w: 'Yes, please buy it.')
    result = execute(target, world, contract(), env={'ORO_MINER_MODEL_PIN': h.SONNET})
    assert len(result.proxy.requests) == 2
    assert all(request['model'] == h.SONNET for request in result.proxy.requests)
    assert any(event.get('reason_code') == 'explicit_sonnet_pin_attempt_cap' for event in result.events)


@pytest.mark.parametrize('actual,status,allowed', [
    ('Capacity must be at least 16.', 'answered', True),
    ('Capacity must be at most 16.', 'answered', False),
    ('Capacity must be at least 16. Delivery Friday is required.', 'answered', False),
    ('I have no preference for capacity.', 'no_preference', True),
    ('I have no preference for capacity. Delivery Friday is required.', 'no_preference', False),
    ('Capacity must be at least 16.', 'no_preference', False),
])
def test_scoped_preference_accounts_for_the_actual_field_operator_and_tail(target, actual, status, allowed):
    world = h.World([h.product('a', 'Widget A', 30, capacity=12),
        h.product('b', 'Widget B', 40, capacity=20)], QUERY,
        shopper=lambda t, w: 'Yes.' if t.lower().startswith('may i buy') else actual)
    def interpret(q, kind, reply):
        if kind != 'preference':
            return h.interpreter()(q, kind, reply)
        return {'reply': {'answer': 'unknown', 'quote': actual}, 'revisions': [], 'unresolved': [],
            'clarification': {'status': status, 'op': 'ge', 'value': 16, 'unit': '', 'hard': True, 'quote': actual}}
    execute(target, world, contract(), interpret=interpret)
    assert bool(world.purchases) is allowed
    if allowed and status == 'answered':
        assert world.purchases[0]['product_id'] == 'b'


def test_not_a_problem_cannot_cover_an_independent_delivery_condition(target):
    actual = 'Not a problem, go ahead. Delivery Friday is required.'
    answers = iter([actual, 'Yes.', 'Yes.'])
    world = h.World([h.product('a', 'Widget A', 30)], QUERY,
        shopper=lambda t, w: next(answers, 'Yes.'))
    execute(target, world, contract(), interpret=h.interpreter({actual: ('yes', [])}))
    assert not world.purchases
