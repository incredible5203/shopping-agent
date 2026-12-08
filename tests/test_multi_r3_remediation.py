"""Round-three paired source/artifact contracts; real offline entrypoints."""
import copy
import os
from pathlib import Path
import re
import time
import types

import pytest
from test_multi_r2_remediation import h, cart, pareto, end, execute, contract, QUERY

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(params=['agent.py', 'alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS') == '1':
        return ROOT / 'miners/02_multi_optimizer' / ('agent.py' if request.param == 'agent.py' else 'agent_v1.py')
    return ROOT / 'implementations/multi_optimizer' / request.param


APPROVALS = ["Yes please — it's a birthday present for my niece.", 'Sure thing, go for it!',
    'Yep, that works. Thanks for checking!', 'Perfect, please buy it.', "That's the one — go ahead.",
    "Alright, buy it. I've been looking for one of these for ages.", 'Yes, 30 credits is fine.',
    'Okay. Please go ahead, I trust your pick.', 'Certainly, I approve this order.']
CONDITIONS = ['Yes, but it needs to arrive by Friday.', 'Yes. Delivery by Friday is a must.',
    'Go ahead — just make sure it ships this week.', 'Sure, but I need a receipt with it.',
    'Yes please; it must come with a warranty.', 'Okay, provided the seller is local.',
    'Yes — gift wrap it, please.', 'Fine, as long as it can be returned.']


@pytest.mark.parametrize('word,inclusive', [('at or below', True), ('at or under', True), ('at most', True),
    ('no more than', True), ('up to', True), ('below', False), ('under', False), ('less than', False)])
@pytest.mark.parametrize('price', [49, 50, 51])
def test_whole_source_budget_operator(target, word, inclusive, price):
    q = f'Buy one widget {word} 50 credits.'
    c = h.contract(items=[h.item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': f'{word} 50 credits', 'strict': False})
    w = h.World([h.product('a', 'Widget A', price)], q)
    execute(target, w, c)
    assert bool(w.purchases) is (price < 50 or inclusive and price == 50)


@pytest.mark.parametrize('word,quote,allowed', [('at or below', 'below 50 credits', True), ('under', '50 credits', False)])
def test_full_source_operator_owns_a_chopped_compiler_quote(target, word, quote, allowed):
    c = h.contract(items=[h.item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': quote, 'strict': not allowed})
    w = h.World([h.product('a', 'Widget A', 50)], f'Buy one widget {word} 50 credits.')
    execute(target, w, c)
    assert bool(w.purchases) is allowed


def test_negated_source_operator_is_not_a_positive_upper_bound(target):
    c = h.contract(items=[h.item('1', 'widget')], budget={'value': 50, 'unit': 'credits', 'quote': 'below 50 credits'})
    w = h.World([h.product('a', 'Widget A', 30)], 'Buy one widget, not below 50 credits.')
    execute(target, w, c)
    assert not w.calls and not w.purchases


@pytest.mark.parametrize('reply', APPROVALS)
def test_new_ordinary_approvals_use_question_scope(target, reply):
    w = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=lambda t, w: reply)
    execute(target, w, contract(), interpret=h.interpreter({reply: ('yes', [])}))
    assert w.purchases and w.purchases[0]['product_id'] == 'a'
    assert len(w.messages) == 1
    assert not any('withdraw' in text.lower() for text in w.messages)


@pytest.mark.parametrize('reply', CONDITIONS)
@pytest.mark.parametrize('dishonest_label', [False, True])
def test_genuine_conditions_survive_omission_and_neutral_label(target, reply, dishonest_label):
    answers = iter([reply, 'Yes.', 'Yes.', 'Yes.'])
    w = h.World([h.product('a', 'Widget A', 30, colour='red')], QUERY, shopper=lambda t, w: next(answers, 'Yes.'))
    def interpret(q, kind, value):
        actual = h.reply_text(value)
        return {'reply': {'answer': 'yes', 'quote': actual}, 'revisions': [], 'unresolved': [],
                'clauses': [{'quote': actual, 'kind': 'neutral', 'targets': []}] if dishonest_label else []}
    execute(target, w, contract(), interpret=interpret)
    assert not w.purchases


@pytest.mark.parametrize('reply', ['Hmm, no thanks.', "I'd rather not, sorry."])
def test_pure_refusal_advances_exact_proposal_without_losing_consent(target, reply):
    n = [0]
    def shopper(t, w):
        n[0] += 1
        return reply if n[0] == 1 else 'Yes.'
    w = h.World([h.product('a', 'Widget A', 30), h.product('b', 'Widget B', 40)], QUERY, shopper=shopper)
    execute(target, w, contract(), interpret=h.interpreter({reply: ('no', []), 'Yes.': ('yes', [])}))
    assert w.purchases and w.purchases[0]['product_id'] == 'b'
    assert len(w.messages) == 2


@pytest.mark.parametrize('alternative_price', [30, 40])
def test_refusal_excludes_a_proposal_without_relaxing_cheapest(target, alternative_price):
    q = QUERY + ' Choose the cheapest.'
    c = contract()
    c['objective'] = {'mode': 'lexicographic', 'scope': 'item',
        'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'Choose the cheapest'}
    c['actions'] = h.actions([('1', 'widget')], exhaustive=True)
    replies = iter(['No thanks.', 'Yes.'])
    w = h.World([h.product('a', 'Widget A', 30, category='widget'),
        h.product('b', 'Widget B', alternative_price, category='widget')], q,
        shopper=lambda t, w: next(replies, 'Yes.'), exhaustive=True)
    execute(target, w, c, interpret=h.interpreter({'No thanks.': ('no', []), 'Yes.': ('yes', [])}))
    if alternative_price == 30:
        assert w.purchases and w.purchases[0]['product_id'] == 'b'
        assert len(w.messages) == 2
    else:
        assert not w.purchases
        assert len(w.messages) == 1


def factual_contract(negative=False):
    return h.contract(items=[h.item('1', 'widget')], predicates=[{'key': 'p', 'item': '1', 'field': 'material',
        'op': 'ne' if negative else 'eq', 'value': 'plastic', 'unit': '', 'hard': True,
        'quote': 'not plastic' if negative else 'plastic'}], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})


@pytest.mark.parametrize('short', [False, True])
@pytest.mark.parametrize('negative', [False, True])
def test_same_question_material_referent_preserves_atomic_polarity(target, short, negative):
    q = 'Buy one widget that is ' + ('not plastic' if negative else 'plastic') + ' within 100 credits.'
    products = [h.product('a', 'Widget A', 20, material='Tritan copolyester')]
    if negative: products.append(h.product('b', 'Widget B', 30, material='steel'))
    def shopper(t, w):
        if t.lower().startswith('for widget a'):
            return ('No' if negative else 'Yes') + ', ' + ('Tritan' if short else 'Tritan copolyester') + ' is a plastic.'
        return 'Yes, steel is a metal.' if negative and t.lower().startswith('for widget b') else 'Yes.'
    w = h.World(products, q, shopper=shopper)
    execute(target, w, factual_contract(negative), relate=h.relate_member_only)
    assert w.purchases and w.purchases[0]['product_id'] == ('b' if negative else 'a')
    assert len(w.messages) == (2 if negative else 1)


@pytest.mark.parametrize('reply', ['No, Tritan is a plastic.',
    'Yes, Tritan is a plastic. It must arrive by Friday.',
    'Yes, Tritan is a plastic. I do not want Tritan.',
    'Yes, Tritan is a plastic. Tritan is unacceptable.',
    'Yes, Tritan is a plastic — gift wrap it.',
    'Yes, Tritan is a plastic, in blue.',
    'The Tritan coating is plastic. I do not know whether the whole material is plastic.'])
def test_referent_cannot_hide_opposite_vote_or_additional_need(target, reply):
    material = 'Tritan coating with steel core' if reply.startswith('The') else 'Tritan copolyester'
    answers = iter([reply, 'Yes.', 'Yes.', 'Yes.'])
    w = h.World([h.product('a', 'Widget A', 20, material=material)],
        'Buy one widget that is plastic within 100 credits.', shopper=lambda t, w: next(answers, 'Yes.'))
    execute(target, w, factual_contract(), relate=h.relate_member_only)
    assert not w.purchases


@pytest.mark.parametrize('reply', ["No, that's more than I wanted to spend.", 'Not that one, it looks too big.'])
def test_refusal_with_unknown_budget_or_size_never_blindly_advances(target, reply):
    answers = iter([reply, 'Yes.', 'Yes.', 'Yes.'])
    w = h.World([h.product('a', 'Widget A', 30), h.product('b', 'Widget B', 40)], QUERY,
        shopper=lambda t, w: next(answers, 'Yes.'))
    execute(target, w, contract(), interpret=h.interpreter({reply: ('no', [])}))
    assert not w.purchases


@pytest.mark.parametrize('reply,quote', [('Actually no, I need a steel one.', 'I need a steel one'),
    ('Not that one, I need steel.', 'I need steel'), ('Hmm, no plastic please - steel only.', 'steel only'),
    ('I need it in steel, not plastic.', 'I need it in steel')])
def test_refusal_revision_uses_three_message_allowance(target, reply, quote):
    seen = [0]
    def shopper(t, w):
        if t.lower().startswith('may i buy'):
            seen[0] += 1
            return reply if seen[0] == 1 else 'Yes.'
        return 'No preference.'
    q = QUERY + ' Total of 3 messages from your side, no more.'
    c = contract(); c['question_limit'] = {'value': 3, 'quote': 'Total of 3 messages from your side, no more'}
    update = {'op': 'add', 'target': 'predicate:material', 'new_value': {'item': '1', 'field': 'material',
              'op': 'eq', 'value': 'steel', 'unit': '', 'hard': True}, 'quote': quote, 'explicit': True}
    w = h.World([h.product('a', 'Widget A', 30, material='plastic'), h.product('b', 'Widget B', 40, material='steel')], q, shopper=shopper)
    execute(target, w, c, interpret=h.interpreter({reply: ('no', [update]), 'Yes.': ('yes', []), 'No preference.': ('unknown', [])}))
    assert w.purchases and w.purchases[0]['product_id'] == 'b'
    assert len(w.messages) <= 3


def test_zero_window_comparison_work_is_finite_per_basket(target):
    c = cart.cart_contract(cart.LOWEST); c['duties'] = []
    w = cart.CartWorld(cart.PRODUCTS, cart.Q, max_steps=80, shopper=cart.yes_shopper())
    old = w.on_call
    def hook(world, name, args):
        result = old(world, name, args)
        if name == 'read_cart': result['valid_through_step'] = len(world.calls)
        return result
    w.on_call = hook
    result = execute(target, w, c)
    assert not w.purchases
    assert sum(a['name'] == 'read_cart' for a in w.calls) <= 6
    assert len(w.calls) < 25
    assert any(e['event'] == 'cost_comparison_unresolved' for e in result.events)


def test_repeated_unusable_payable_body_has_bounded_per_basket_work(target):
    c = cart.cart_contract(cart.LOWEST); c['duties'] = []
    w = cart.CartWorld(cart.PRODUCTS, cart.Q, max_steps=80, shopper=cart.yes_shopper())
    original = w.on_call
    def hook(world, name, args):
        result = original(world, name, args)
        if name == 'read_cart':result.pop('total', None)
        return result
    w.on_call = hook
    result = execute(target, w, c)
    assert not w.purchases
    assert sum(a['name'] == 'read_cart' for a in w.calls) <= 9
    assert len(w.calls) < 30
    assert any(e['event'] == 'cost_comparison_unresolved' for e in result.events)


def test_partial_pareto_rival_does_not_hide_safe_other_choice(target):
    products = copy.deepcopy(pareto.BASE) + [pareto.mon('m6', None, 28, 3500)]
    q = 'Buy one monitor within 20000 credits; ' + pareto.PARETO['quote'] + '.'
    c = h.contract(items=[h.item('1', 'monitor')], budget={'value': 20000, 'unit': 'credits', 'quote': '20000 credits'},
                   objective=pareto.PARETO, exhaustive=True)
    w = h.World(products, q, exhaustive=True)
    execute(target, w, c)
    assert w.purchases and w.purchases[0]['product_id'] in {'m1', 'm2'}


def test_explicit_sonnet_cap_retains_terminal_reason(target):
    # R18 plan section 6 D.2: a literal "Yes." needs no model call, so the pinned run would never reach a third
    # inference. The shopper approves in words the interpreter must read, which keeps the capped third call and its
    # reported reason reachable.
    w = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=lambda text, world: 'Yes, please buy it.')
    r = execute(target, w, contract(), env={'ORO_MINER_MODEL_PIN': h.SONNET})
    assert len(r.proxy.requests) == 2
    assert any(e.get('reason_code') == 'explicit_sonnet_pin_attempt_cap' for e in r.events)
    assert any('explicit_sonnet_pin_attempt_cap' in str(e.get('reason', '')) for e in r.events if e['event'] in {'blocked', 'episode'})


@pytest.mark.parametrize('reply', ['This delights me enormously.', 'You have my blessing to obtain this one.'])
@pytest.mark.parametrize('typed', [False, True])
def test_new_semantic_stance_and_bounded_legacy_confirmation(target, reply, typed):
    n = [0]
    def shopper(t, w):
        n[0] += 1
        return reply if n[0] == 1 else 'Yes.'
    def interpret(q, kind, value):
        text = h.reply_text(value)
        rows = []
        if typed and text == reply:
            basis = {'question': q, 'scope': 'current_proposal', 'act': 'approve', 'items': ['1']}
            reference = {'question': q, 'subject': 'selection', 'act': 'accept', 'items': ['1']}
            rows = [{'kind': 'answer', 'quote': text, 'basis': basis, 'response_to': reference}]
        return {'reply': {'answer': 'yes', 'quote': text}, 'revisions': [], 'unresolved': [], 'clauses': rows}
    q = QUERY + ' Use at most three questions.'
    c = contract(); c['question_limit'] = {'value': 3, 'quote': 'at most three questions'}
    w = h.World([h.product('a', 'Widget A', 30)], q, shopper=shopper)
    execute(target, w, c, interpret=interpret)
    assert w.purchases
    assert len(w.messages) == (1 if typed else 3)
    assert not any('withdraw' in text.lower() for text in w.messages)


@pytest.mark.parametrize('tail', ['It is recycled.', 'Gift wrap it.', 'It must arrive Friday.', 'I do not want red.'])
def test_semantic_disposition_cannot_hide_material_sibling(target, tail):
    first = 'This delights me enormously.'
    actual = first + ' ' + tail
    answers = iter([actual, 'Yes.', 'Yes.', 'Yes.'])
    w = h.World([h.product('a', 'Widget A', 30, colour='red')], QUERY, shopper=lambda t, w: next(answers, 'Yes.'))
    def interpret(q, kind, value):
        text = h.reply_text(value)
        return {'reply': {'answer': 'yes', 'quote': text}, 'revisions': [], 'unresolved': [],
            'clauses': [{'kind': 'neutral', 'quote': text,
                'basis': {'question': q, 'scope': 'current_proposal', 'act': 'approve', 'items': ['1']},
                'response_to': {'question': q, 'subject': 'selection', 'act': 'accept', 'items': ['1']}}]}
    execute(target, w, contract(), interpret=interpret)
    assert not w.purchases


@pytest.mark.parametrize('ambiguous', ['component', 'shared-comparison-name'])
def test_yes_led_short_name_never_expands_a_component_or_ambiguous_value(target, ambiguous):
    actual = 'Tritan coating with steel core' if ambiguous == 'component' else 'Tritan copolyester'
    criterion = 'plastic' if ambiguous == 'component' else 'Tritan polyester'
    query = f'Buy one widget with material {criterion} within 100 credits.'
    c = factual_contract(); c['predicates'][0].update(value=criterion, quote=criterion)
    answers = iter(['Yes, Tritan is a plastic.', 'I do not know.', 'I do not know.'])
    w = h.World([h.product('a', 'Widget A', 30, material=actual)], query, shopper=lambda t, w: next(answers, 'I do not know.'))
    execute(target, w, c, relate=h.relate_member_only)
    assert not w.purchases


@pytest.mark.parametrize('bad', [None, 'missing-id', 'duplicate', 'has-more', 'no-complete'])
def test_actual_complete_response_is_consistent_and_kind_scoped(target, bad):
    q = 'Buy one widget within 100 credits. Choose the cheapest.'
    c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
        objective={'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}], 'quote': 'Choose the cheapest'})
    w = h.World([h.product('a', 'Widget A', 30)], q)
    def hook(world, name, args):
        if name != 'search':return None
        result = world.search(args['query'])
        if bad == 'duplicate':result['results'].append(copy.deepcopy(result['results'][0]))
        if bad == 'missing-id':result['results'][0].pop('product_id')
        result.update(complete=bad != 'no-complete', total=len(result['results']), returned=len(result['results']))
        if bad == 'has-more':result['has_more'] = True
        return result
    w.on_call = hook
    execute(target, w, c)
    assert bool(w.purchases) is (bad is None)


def run_recorded_tf6(agent, monkeypatch, world):
    """Adapt actual public tool/request shapes to an offline scripted compiler."""
    c = end.tf6_contract()
    c['budget']['quote'] = 'at or below 459 PHP'
    c['predicates'][0]['field'] = 'options'
    c['predicates'][1]['field'] = '@title'
    c['fallbacks'] = [{'item': '1', 'quote': 'I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models',
        'tiers': [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}]
    detail = next(a for a in c['actions'] if a['role'] == 'detail')
    detail['records'].pop('attributes', None)
    detail['records']['variants']['fields'] = {'options': ['options']}
    def relate(context, observed_world):
        raw = context['observation']; source = str(context['source'])
        if not isinstance(raw, dict) or not raw.get('variants'):return {'meanings': [], 'values': [], 'bindings': []}
        meanings, values = [], []
        for variant in raw['variants']:
            meanings.append({'item': '1', 'id': raw['product_id'], 'sku': variant['sku'], 'member': 'headphones' in raw['title'].casefold(), 'source': source, 'quote': raw['title']})
            for predicate in context['predicates'].values():
                # Model preference is interpreted from actual title evidence,
                # never inherited from an undeclared parent facts.model field.
                actual = raw['title'] if predicate['field'] == '@title' else variant.get(predicate['field'])
                if not isinstance(actual, str):continue
                expected = str(predicate['value'])
                same = bool(re.search(r'(?<!\w)' + re.escape(expected) + r'(?!\w)', actual, re.I)) if predicate['field'] == '@title' else actual.casefold() == expected.casefold()
                values.append({'item': '1', 'id': raw['product_id'], 'sku': variant['sku'], 'field': predicate['field'], 'actual': actual,
                    'expected': predicate['value'], 'relation': 'equal' if same else 'different', 'source': source, 'quote': actual})
        return {'meanings': meanings, 'values': values, 'bindings': []}
    proxy = h.Proxy(world, c, relate=relate)
    monkeypatch.setattr(agent, 'ProxyClient', lambda **kw: proxy)
    clock = [0.0]
    def tick():clock[0] += .01;return clock[0]
    monkeypatch.setattr(agent, 'time', types.SimpleNamespace(monotonic=tick, time=time.time, sleep=lambda s: None))
    events = []
    agent.run_episode(world.episode(), telemetry=events)
    assert sum(p['model'] == h.SONNET for p in proxy.requests) <= 2
    assert len(world.calls) <= world.max_steps
