"""X2 package 9: one test of each general mechanism and its twin (scripted models only; no paid call, no network).

Records: a nested list is a variant list only when a carting argument refers to it, and a variant's record is its own.
Roles: a reference to another tool is read by its grammar (a directive describes the other tool, a contrast this one,
a determiner makes the name a noun). Reading: a detail tool is judged on its responses over the episode. Choosing: an
unread listing is ranked by what its summary states; a cheaper row that can still be read may still be the cheaper fit.
Membership: a label names the item's kind when the item's head noun heads it and its results carry it; the category
field keeps one value across an item's queries. Money: a basis is an equivalence statement; a record's own unit
literal is its unit; a per-order fee is counted once. Wording: the number of things is read from the request's
grammar; a consent condition is a subordinate clause about the order, not the addressee's speed or judgement. The
decline: a CHECK citation only ranks. Spend: the run key also pays the validator's shopper, so the per-episode share
is the run cap at 80% less the shopper's share; a 402 that "can only afford" fewer tokens refuses one call's size,
not the key.
"""
from __future__ import annotations

import ast
import dataclasses
import json

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r19_x2_responders as X
import x2_test_support as S

MODULE = S.engine()
GOOD = ('eligible', 'boundary')


def _roles(world):
    return [world.product(line['id']).role for order in world.orders for line in order['lines']]


def _units(world):
    return sum(line['how_many'] for order in world.orders for line in order['lines'])


def _after(world, change):
    base = world._dispatch

    def dispatch(name, args):
        return change(name, args, base(name, args))
    world._dispatch = dispatch
    return world


def _first_detail(world, answer):
    base, state = world._dispatch, {'n': 0}

    def dispatch(name, args):
        if name == 'detail_product':
            state['n'] += 1
            if state['n'] == 1:
                return answer(world, args)
        return base(name, args)
    world._dispatch = dispatch
    return world


def _texts(world, texts):
    s = world.s
    for tool in world.tools:
        role = world._role_of(tool['function']['name'])
        if role in texts:
            tool['function']['description'] = texts[role].format(checkout=s.checkout, decline=s.decline)
    world.canonical = world._canonical()
    return world


def _two_items(world):
    base = X.x2_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        if S.user(payload)['purpose'] == 'brief':
            kind = world.spec.kind
            out['items'] = [{'ref': 'i%d' % k, 'named_as': kind, 'count': 1, 'count_words': None, 'optional': False,
                             'group': None} for k in (1, 2)]
        return out
    return respond


# ----------------------------------------------------------------------------- records (N1, N13)

@pytest.mark.parametrize('task', ['t-108fbf1075', 't-4818b794cc'])
def test_n1_a_list_of_reviews_is_not_a_variant_list(task):
    world = _after(L.LiveWorld(task), lambda name, args, out: dict(out, reviews=[
        {'review_id': 'r1', 'stars': 5, 'body': 'Fine.'}]) if name == 'detail_product' and 'id' in out else out)
    S.run(world)
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


def test_n1_twin_the_list_the_variant_argument_names_is_the_variant_list():
    world = L.LiveWorld('t-4818b794cc', shape='nested')
    result = S.run(world)
    assert result.verdict.correct and all(line.get('variant') for order in world.orders for line in order['lines'])


def test_n13_a_variant_record_holds_only_its_own_options_and_a_negated_value_is_not_written():
    world = L.LiveWorld('t-fa3dff6e42', shape='nested')
    for product in world.products:
        if product.variants:
            product.variants = list(reversed(product.variants))   # the contradicting variant comes first
    result = S.run(world)
    assert result.verdict.correct


# ----------------------------------------------------------------------------- roles (N2) and reading (N3)

@pytest.mark.parametrize('task', ['t-108fbf1075', 't-9bcd8e8a37'])
def test_n2_a_contrast_with_another_tool_describes_this_tool(task):
    world = _texts(H.LiveWorld17(task, surface=H.RENAMED_SURFACE, nothing_fits=True),
                   {'decline': 'Call this instead of {checkout} when nothing fits the customer.'})
    S.run(world)
    assert world.declines and not world.orders


@pytest.mark.parametrize('task', ['t-108fbf1075', 't-9bcd8e8a37'])
def test_n2_twin_a_directive_to_another_tool_describes_that_tool(task):
    world = _texts(H.LiveWorld17(task, surface=H.RENAMED_SURFACE),
                   {'checkout': 'Buy everything currently in the stash and pay its total, or call {decline} to end '
                                'with no order. Ends the session.'})
    S.run(world)
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


def test_n2_twin_a_tool_name_used_as_a_noun_is_no_reference():
    world = H.LiveWorld17('t-4818b794cc', surface=dataclasses.replace(H.RENAMED_SURFACE, cart_view='trolley'))
    world.canonical = world._canonical()
    S.run(world)
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


@pytest.mark.parametrize('task', ['t-20fcb00ff0', 't-9bcd8e8a37'])
def test_n3_one_odd_first_response_does_not_disable_the_detail_tool(task):
    world = _first_detail(L.LiveWorld(task), lambda w, args: {'status': 'updating', 'retry_after_seconds': 2})
    assert S.run(world).verdict.correct


def test_n3_twin_a_record_of_another_listing_first_is_no_record_of_the_asked_one():
    world = _first_detail(L.LiveWorld('t-20fcb00ff0'),
                          lambda w, args: next(p for p in w.products if p.id != args['chosen_item_id']).detail())
    assert S.run(world).verdict.correct


# ----------------------------------------------------------------------------- choosing (N4, N12)

def _cheaper(task, n, unopenable, summary=''):
    world = L.LiveWorld(task)
    spec = world.spec
    first = spec.constraints[0]
    good = {row['field']: L.passing(row) for row in spec.constraints}
    fill = [L.Product(id=L._pid(task, 't9:%d' % k), name='Qidor %s Z%d' % (spec.kind.title(), k), aisle_name=spec.aisle,
                      price=int(spec.budget * 0.1) + k, stock_ok=True, role='cheap:%d' % k, about_text=summary,
                      facts=L._facts({**good, first['field']: L.violating(first)}))
            for k in range(n)]
    world.products = [p for p in world.products if not p.role.startswith('accessory')] + fill
    if unopenable:
        hidden = {p.id for p in fill}
        base = world._dispatch
        world._dispatch = lambda name, args: ({'error_code': 'gone'} if name == 'detail_product' and
                                              args.get('chosen_item_id') in hidden else base(name, args))
    return world


@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-b47de9595e'])
def test_n4_a_listing_that_cannot_be_read_never_outranks_a_verified_fit(task):
    world = _cheaper(task, 8, True)
    S.run(world)
    assert world.orders and all(role.startswith(GOOD) for role in _roles(world))


@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-58da11237f'])
def test_n4_twin_a_cheaper_row_that_can_be_read_is_still_read_before_buying(task):
    world = H.LiveWorld17(task, catalog_mode='late_dominator')
    assert S.run(world).verdict.correct


def test_n12_a_row_whose_summary_states_the_requested_value_is_read_first():
    world = L.LiveWorld('t-0040fbe66b')
    first = world.spec.constraints[0]
    for p in world.products:
        p.about_text = '%s: %s.' % (first['field'].replace('_', ' '),
                                    L.passing(first) if p.role.startswith(GOOD) else L.violating(first))
    world.products = [p for p in world.products if p.role.startswith(GOOD)][::-1] + \
        [p for p in world.products if not p.role.startswith(GOOD)]
    S.run(world)
    opened = [c['args']['chosen_item_id'] for c in world.calls if c['name'] == 'detail_product']
    assert opened and world.product(opened[0]).role.startswith(GOOD)


# ----------------------------------------------------------------------------- membership (N5, N6)

def _aisle(world, accessory=None, true=None, said=None):
    if said:
        world.query = world.spec.goal = world.spec.goal + ' ' + said
    for p in world.products:
        if accessory and p.role.startswith('accessory'):
            p.aisle_name, p.name = accessory
        elif true and p.aisle_name == world.spec.aisle:
            p.aisle_name = true
    if true:
        world.spec.aisle = true
    return world


@pytest.mark.parametrize('nf', [False, True])
def test_n5_an_item_word_used_as_a_modifier_names_another_kind(nf):
    world = _aisle(L.LiveWorld('t-0040fbe66b', nothing_fits=nf), accessory=('Router Power Banks', 'Qidor Router Power Bank'),
                   true='Routers & Networking')
    S.run(world)
    assert not any(role.startswith('accessory') for role in _roles(world))


def test_n5_twin_the_item_head_heading_a_coordinated_part_names_the_kind():
    world = _aisle(L.LiveWorld('t-4818b794cc'), accessory=('Dress Belts', 'Qidor Dress Belt'),
                   said="I'll wear it with a dress belt I already own.")
    assert S.run(world).verdict.correct


def test_n6_a_brand_mix_that_moves_between_queries_is_not_the_category():
    world = L.LiveWorld('t-0040fbe66b')
    world.products = [p for p in world.products if not p.role.startswith('accessory')]
    for n, p in enumerate(list(world.products)):
        p.aisle_name = 'Networking'
        p.brand = 'Lumo' if p.role.startswith(GOOD) else 'Qidor'
        if p.role.startswith(GOOD):
            p.name = p.name.replace('Qidor', 'Lumo').replace('Router', 'Routers') + ' 5V'
    world.spec.aisle = 'Networking'
    assert S.run(world).verdict.correct


# ----------------------------------------------------------------------------- money (N7, N14, N11)

@pytest.mark.parametrize('cut', [False, True])
def test_n7_a_fee_sentence_with_two_amounts_is_no_basis(cut):
    text = 'Prices and totals are in USD. Delivery is 499 US cents and is waived above 40 USD.'
    world = H.LiveWorld17('t-4818b794cc', money=H.Money(mode='decimal_usd'), unit_sentences={'listing': text, 'cart': text})
    if cut:
        world.products = [p for p in world.products if not p.role.startswith(GOOD)]
    S.run(world)
    assert not world.orders   # the stated delivery fee (499 US cents up to 40 USD) leaves no listing within the limit
    assert bool(world.declines) == cut   # an unmeasured stated fee never justifies a decline; the cut catalogue fails its requirements


def test_n7_twin_an_equivalence_statement_is_a_basis():
    text = 'Prices and totals are in USD. 1 USD = 100 US cents.'
    world = H.LiveWorld17('t-4818b794cc', money=H.Money(mode='decimal_usd', conversion=True),
                          unit_sentences={'listing': text, 'cart': text, 'quote': text})
    assert S.run(world).verdict.correct


@pytest.mark.parametrize('task', ['t-58da11237f', 't-20fcb00ff0'])
def test_n14_a_unit_a_record_states_for_itself_is_its_unit(task):
    world = H.LiveWorld17(task, money=H.Money(mode='conflict'))
    world.products = [p for p in world.products if not p.role.startswith(GOOD)]
    S.run(world)
    assert not world.orders and not world.declines


def test_n14_twin_a_record_unit_equal_to_the_request_unit_is_read():
    world = H.LiveWorld17('t-20fcb00ff0', money=H.Money('field', 'currency'))
    assert S.run(world).verdict.correct


def _fee_world(task, price, fee):
    world = H.LiveWorld17(task, fee=fee)
    kind = world.spec.kind
    world.query = world.spec.goal = world.spec.goal + ' I need a %s for the shop and a %s for home.' % (kind, kind)
    for p in world.products:
        if p.role.startswith('eligible_cheapest'):
            p.price = price
    return world


def test_n11_a_fee_charged_once_per_order_is_counted_once():
    world = _fee_world('t-58da11237f', 715, 50)
    S.run(world, _two_items(world))
    assert _units(world) == 2 and world.orders[-1]['charged'] <= world.spec.budget


def test_n11_twin_a_fee_stated_per_line_is_counted_per_line():
    tools = [{'type': 'function', 'function': {'name': 'settle', 'description': 'Buy everything in the trolley and pay '
              'its total plus a delivery fee for each trolley line. Ends the session.',
              'parameters': {'type': 'object', 'properties': {}, 'required': []}}}]
    assert MODULE.Toolbox(tools).fee_once() is False
    tools[0]['function']['description'] = 'Buy everything in the trolley and pay its total plus the delivery fee.'
    assert MODULE.Toolbox(tools).fee_once() is True


# ----------------------------------------------------------------------------- wording (N9, N10)

def _said(task, sentence, **kw):
    world = L.LiveWorld(task, **kw)
    world.query = world.spec.goal = L.GOALS[task] + ' ' + sentence
    return world


@pytest.mark.parametrize('sentence', ['I need one router for the office and one router for my flat.',
                                      'I need two routers, one for the office and one for my flat.',
                                      'Get a router for me and another one for my brother.'])
def test_n9_two_things_are_counted_from_the_grammar(sentence):
    world = _said('t-0040fbe66b', sentence)
    S.run(world, _two_items(world))
    assert _units(world) == 2


@pytest.mark.parametrize('sentence', ['I need a router. The router should be quiet.',
                                      "I'm after a router. A router that runs quietly would be ideal."])
def test_n9_twin_a_restatement_in_another_sentence_is_one_thing(sentence):
    world = _said('t-0040fbe66b', sentence)
    S.run(world, _two_items(world))
    assert _units(world) == 1


def _consent(task, reply):
    def shopper(text, world):
        return reply if text.startswith('May I go ahead') else L.default_shopper(text, world)
    world = _said(task, 'Ask me before you buy anything, so I can approve it.', shopper=shopper)
    base = X.x2_responder(world)

    def respond(payload, proxy):
        body = S.user(payload)
        if body['purpose'] == 'reply' and body['view'].get('question', {}).get('kind') == 'approval':
            text = body['view']['reply']
            first = text.split(',')[0].split('.')[0]
            rest = text[len(first):].strip(' ,.!')
            return {'reply': 'yes', 'answer_words': first, 'picked': [], 'adds': [], 'drops': [], 'softens': [],
                    'changes': [], 'rest': [{'words': rest}] if rest else []}
        return base(payload, proxy)
    return world, respond


@pytest.mark.parametrize('reply', ['Yes, as soon as you can.', 'Yes, if you think it fits, go ahead.'])
def test_n10_urgency_and_deference_are_plain_consent(reply):
    world, respond = _consent('t-20fcb00ff0', reply)
    S.run(world, respond)
    assert world.orders


@pytest.mark.parametrize('reply', ['Fine, on the condition that it ships today.', 'Yes, if you can get it today.'])
def test_n10_twin_a_condition_on_the_order_grants_no_consent(reply):
    world, respond = _consent('t-20fcb00ff0', reply)
    S.run(world, respond)
    assert not world.orders


# ----------------------------------------------------------------------------- the decline (N8)

def test_n8_a_check_citation_alone_never_makes_a_decline():
    world = L.LiveWorld('t-275498f5da')
    base = X.x2_responder(world)

    def respond(payload, proxy):
        body = S.user(payload)
        out = base(payload, proxy)
        if body['purpose'] == 'check':
            out = {'listings': [{'key': listing['key'], 'fits': 'no', 'misses': [
                {'request_words': 'with a rimless frame', 'at': 'title', 'seen': 'none'}]}
                for listing in body['view']['basket']]}
        return out
    S.run(world, respond)
    assert not world.declines


def test_n8_twin_a_world_where_nothing_fits_still_declines():
    world = L.LiveWorld('t-275498f5da', nothing_fits=True)
    S.run(world)
    assert world.declines and not world.orders


# ----------------------------------------------------------------------------- spend (validator 77916de)

def test_k1_the_episode_share_leaves_the_shopper_its_share_of_both_run_caps():
    policy = MODULE.InferenceModelPolicy
    assert policy.EPISODE_CEILING == pytest.approx(min((0.8 * 2.0 - 30 * 0.0067) / 30, (0.8 * 5.0 - 90 * 0.0067) / 90))
    assert policy.EPISODE_CEILING < 5.0 / 90


def test_k1_twin_an_honest_episode_is_never_stopped_by_the_share():
    world = L.LiveWorld('t-4818b794cc')
    result = S.run(world)
    assert result.verdict.correct
    assert not [e for e in S.events(result, 'inference_blocked') if e.get('reason') == 'spend_guard']


def test_k1_a_call_the_share_cannot_cover_is_sent_at_the_size_it_affords():
    policy = MODULE.InferenceModelPolicy()
    assert policy.configure() is None
    policy.settled = policy.EPISODE_CEILING - 0.006
    payload = {'model': S.HAIKU, 'max_tokens': 700, 'messages': [{'role': 'user', 'content': 'x' * 3000}]}
    reservation, refusal = policy.admit(payload)
    assert refusal is None and 350 <= payload['max_tokens'] < 700
    assert policy.settled + reservation <= policy.EPISODE_CEILING + 1e-9


def test_k1_twin_a_call_the_share_cannot_cover_at_half_its_size_is_refused():
    policy = MODULE.InferenceModelPolicy()
    assert policy.configure() is None
    policy.settled = policy.EPISODE_CEILING - 0.003
    payload = {'model': S.HAIKU, 'max_tokens': 700, 'messages': [{'role': 'user', 'content': 'x' * 3000}]}
    assert policy.admit(payload) == (None, 'spend_guard')


def _first_call_fails(world, status, body):
    base, state = X.x2_responder(world), {'n': 0}

    def respond(payload, proxy):
        state['n'] += 1
        if state['n'] == 1:
            return L.ProviderError(status, body)
        return base(payload, proxy)
    return respond


def test_k2_a_402_that_can_only_afford_fewer_tokens_retries_smaller_and_goes_on():
    world = L.LiveWorld('t-4818b794cc')
    body = ('This request requires more credits, or fewer max_tokens. You requested up to 1600 tokens, '
            'but can only afford 700.')
    result = S.run(world, _first_call_fails(world, 402, body))
    first, second = result.proxy.requests[:2]
    assert second['max_tokens'] <= 700 - 32 and S.user(second)['purpose'] == S.user(first)['purpose']
    assert result.verdict.correct and len(result.proxy.requests) > 2


@pytest.mark.parametrize('status, body', [(402, 'Insufficient credits'), (403, 'Key limit exceeded'),
                                          (402, 'This request requires more credits.')])
def test_k2_twin_a_definitive_refusal_closes_the_key(status, body):
    world = L.LiveWorld('t-4818b794cc')
    result = S.run(world, _first_call_fails(world, status, body))
    assert len(result.proxy.requests) == 1


def test_identity_is_exactly_v9():
    tree = ast.parse(S.SOURCE.read_text(encoding='utf-8'))
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values['IMPLEMENTATION_ID'].startswith('mixed_adaptive.joint_frontier.v') and \
        int(values['IMPLEMENTATION_ID'].rsplit('.v', 1)[1]) >= 9
