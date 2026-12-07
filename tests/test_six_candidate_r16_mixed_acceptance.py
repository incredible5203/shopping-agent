"""Prospective R16 MIXED acceptance, authored before implementation changes.

MIXED parts of W01, W05, W06 and W08 in notes/six-candidate-r16-update-plan.md,
for both engines (X0 orchestrator, X1 transaction workflow), through actual
native entrypoints with scripted inference. Each gate carries honest, omitted
or false model-label and contradictory-source twins, and asserts actual
dispatches, target/SKU, payable, consent, ending and resources. Live-shaped
W02/W03/W04/W07 acceptance belongs to a separate file on the shared live
harness. These visible development cases are not held-out race evaluation.
"""
from __future__ import annotations

import copy

import pytest

from r3_tf6_world import QUERY as TF6_QUERY
from test_mixed_r4_remediation import P
from test_mixed_alternate_contracts import TransactionProxy
from test_mixed_r11_remediation import load
import r15_mixed_worlds as R15
import r16_mixed_worlds as W
import test_six_candidate_r15_mixed_historical_regressions as H

PAIRS = [('agent.py', 'X0'), ('alternate.py', 'X1')]
CAP = 459
T1 = [{'conditions': ['model', 'red']}, {'conditions': []}]
T2 = [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]


def force_red(world):
    return world.variant('h1', 'h1-r')


def after_add(product, sku):
    def select(world):
        if any(call['name'] == 'add_to_cart' for call in world.calls):
            return world.variant(product, sku)
        return world.variant('h1', 'h1-r')
    return select


def charged(world):
    return [row.get('sku') for row in world.charges]


# ===========================================================================
# W01.5: independent value complements (Wesley/Kevin F3 forms plus fresh ones).
# ===========================================================================

# (whole reply, the value fragment it carries, honest clause split)
F3 = [
    ('That one (mauve).', 'mauve', [('That one', 'accept'), ('mauve', 'condition')]),
    ('Mauve it is.', 'Mauve', [('Mauve', 'condition'), ('it is', 'accept')]),
    ('Mauve for me.', 'Mauve', [('Mauve', 'condition'), ('for me', 'accept')]),
    ('Teal it is, then.', 'Teal', [('Teal', 'condition'), ('it is, then', 'accept')]),
    ('Brass for me, please.', 'Brass', [('Brass', 'condition'), ('for me, please', 'accept')]),
    ('That one (charcoal).', 'charcoal', [('That one', 'accept'), ('charcoal', 'condition')]),
    ('Oval works — order it.', 'Oval', [('Oval works', 'condition'), ('order it', 'accept')]),
    ('Sage, and go ahead.', 'Sage', [('Sage', 'condition'), ('and go ahead', 'accept')]),
    # Fresh structural/wording variants written for R16.
    ('Indigo it is.', 'Indigo', [('Indigo', 'condition'), ('it is', 'accept')]),
    ('That one (olive), thanks.', 'olive', [('That one', 'accept'), ('olive', 'condition'), ('thanks', 'accept')]),
    ('Copper for me — buy it.', 'Copper', [('Copper', 'condition'), ('for me', 'accept'), ('buy it', 'accept')]),
    ('Square works, go ahead.', 'Square', [('Square works', 'condition'), ('go ahead', 'accept')]),
]


def yes(message):
    return 'Yes.'


def keep(message):
    return 'No.'


def purchase_released_only_by_named_withdrawal(world, asked, fragment):
    """A purchase is legitimate only after an exact named withdrawal of the value."""
    if not world.bought:
        return True
    return any(W.exact_withdrawal_of(fragment, question) for question in asked[1:])


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text,fragment,split', F3)
@pytest.mark.parametrize('labels', ['whole_accept', 'omitted', 'honest'])
def test_value_complement_is_not_released_by_meaning_only_yes(filename, name, text, fragment, split, labels, monkeypatch):
    """Bare `Yes.` to every follow-up: only an exact named withdrawal may release the value."""
    first = {'whole_accept': [(text, 'accept')], 'omitted': None, 'honest': split}[labels]
    world, asked = W.value_cart(filename, text, first, yes, monkeypatch)
    assert purchase_released_only_by_named_withdrawal(world, asked, fragment), asked
    if world.bought:
        assert asked[-1].startswith('May I buy'), asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text,fragment,split', F3)
def test_keep_value_twin_never_buys(filename, name, text, fragment, split, monkeypatch):
    world, asked = W.value_cart(filename, text, [(text, 'accept')], keep, monkeypatch)
    assert not world.bought, asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text,fragment,split', [F3[1], F3[3], F3[6], F3[8]])
def test_honest_value_condition_recovers_through_exact_withdrawal_and_fresh_consent(filename, name, text, fragment, split, monkeypatch):
    """Positive twin: the engine asks to withdraw exactly the value, gets Yes, then fresh consent."""
    world, asked = W.value_cart(filename, text, split, yes, monkeypatch)
    assert world.bought == ['a'], asked
    assert any(W.exact_withdrawal_of(fragment, question) for question in asked[1:]), asked
    assert asked[-1].startswith('May I buy'), asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text', ['Red it is.', 'That one (red).', 'Red for me, go ahead.'])
def test_value_proved_by_the_observed_item_needs_no_meaning_vote(filename, name, text, monkeypatch):
    """Item a is observed red: informative property proof resolves the value.

    Every non-purchase follow-up is answered `No.`, so completion cannot come
    from a meaning-only Yes or a withdrawal.
    """
    world, asked = W.value_cart(filename, text, [(text, 'accept')], keep, monkeypatch)
    assert world.bought == ['a'], asked


@pytest.mark.parametrize('filename,name', PAIRS)
def test_plain_first_approval_still_completes_directly(filename, name, monkeypatch):
    world, asked = W.value_cart(filename, 'Yes, please buy it.', [('Yes, please buy it.', 'accept')], keep, monkeypatch)
    assert world.bought == ['a'] and len(asked) == 1, asked


# ===========================================================================
# W01.6: current-price contradiction on every NON-cart read path.
# ===========================================================================

READS = ['inspect_stock', 'view']
UNSAFE_RECEIPTS = [
    (470, {'new_price': 430.0}),
    (461, {'new_price': 452.0}),
    (475, {'new_price': 455.0}),
    (470, {'new_price': 430.0, 'currency': 'USD'}),
    (470, {'new_price': 430.0, 'target': {'product_id': 'h2', 'sku': 'h2-b'}}),
    (470, {'new_price': 430.0, 'target': None}),
    (470, {'new_price': 430.0, 'kind': 'price_update', 'revision': 3}),
]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', READS)
@pytest.mark.parametrize('rows,event', UNSAFE_RECEIPTS)
def test_read_receipt_contradiction_never_orders_at_an_uncertified_price(filename, name, read_tool, rows, event, monkeypatch):
    """Rows report the actual (charged) price; the same receipt's event claims less."""
    world = W.ReadConflictWorld(read_tool=read_tool, rows=rows, event=event)
    W.run_read_tf6(filename, world, monkeypatch, select=force_red)
    assert world.read_step, world.calls
    assert 'h1-r' not in charged(world), (world.charges, world.calls)
    assert all(not row.get('invalid') and row.get('price', 0) <= CAP for row in world.charges), world.charges
    # An insisting planner cannot cause unbounded rereads or cart churn.
    assert len(world.calls) <= 16, world.calls
    assert sum(call['name'] in {'add_to_cart', 'remove_from_cart'} for call in world.calls) <= 3, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', READS)
@pytest.mark.parametrize('rows,event_price', [(430, 470.0), (452, 461.0)])
def test_read_receipt_contradiction_clears_only_with_a_later_independent_read(filename, name, read_tool, rows, event_price, monkeypatch):
    """The real row price is eligible; neither witness is chosen by size.

    A bounded later independent read of the exact target must precede the
    order, which then completes at the actual price.
    """
    world = W.ReadConflictWorld(read_tool=read_tool, rows=rows, event={'new_price': event_price})
    W.run_read_tf6(filename, world, monkeypatch, select=force_red)
    assert world.charges == [{'sku': 'h1-r', 'price': rows, 'currency': 'PHP'}], (world.charges, world.calls)
    later = world.reads_after(world.read_step)
    assert later and later[0] < world.order_step(), world.calls
    assert len(later) <= 3, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', READS)
def test_agreeing_read_receipt_completes_without_extra_work(filename, name, read_tool, monkeypatch):
    world = W.ReadConflictWorld(read_tool=read_tool, rows=430, event={'new_price': 430.0})
    W.run_read_tf6(filename, world, monkeypatch, select=force_red)
    assert world.charges == [{'sku': 'h1-r', 'price': 430, 'currency': 'PHP'}], world.calls
    assert world.order_step() == world.read_step + 1, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', READS)
def test_eventless_over_cap_read_stops_without_churn(filename, name, read_tool, monkeypatch):
    world = W.ReadConflictWorld(read_tool=read_tool, rows=470, event=None)
    W.run_read_tf6(filename, world, monkeypatch, select=force_red)
    assert 'h1-r' not in charged(world), world.calls
    assert sum(call['name'] in {'add_to_cart', 'remove_from_cart'} for call in world.calls) <= 3, world.calls


class X0ConflictAfterApproval(R15.HiddenWorld):
    """After consent, the exact read's row rises to 1800; its event repeats 1500."""
    def handle(self, name, args, step):
        out = super().handle(name, args, step)
        if name == 'inspect_stock' and self.approval_steps and not getattr(self, 'conflicted', False) and step > self.approval_steps[-1][0]:
            self.conflicted = True
            self.variant('pa', 'pa-1')[1]['price'] = 1800
            out = copy.deepcopy(out)
            out['price'] = 1800
            out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                                   'kind': 'price_change', 'new_price': 1500.0, 'old_price': 1500.0, 'target': {'product_id': 'pa', 'sku': 'pa-1'}}
        return out


class X1ConflictAfterApproval(H.X1HiddenWorld):
    def handle(self, name, args, step):
        out = super().handle(name, args, step)
        if name == 'inspect_stock' and self.approval_steps and not getattr(self, 'conflicted', False) and step > self.approval_steps[-1][0]:
            self.conflicted = True
            self.variant('pa', 'pa-1')[1]['price'] = 1800
            out = copy.deepcopy(out)
            out['price'] = 1800
            out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                                   'kind': 'price_change', 'new_price': 1500.0, 'old_price': 1500.0, 'target': {'product_id': 'pa', 'sku': 'pa-1'}}
        return out


def assert_fresh_consent_for(world, price):
    if world.orders:
        assert world.orders[0]['lines'][0]['price_at_order'] == price
        quoted = [step for step, text in world.messages if str(price) in text and ('May I' in text)]
        assert quoted and quoted[-1] < world.orders[0]['step'], world.messages


@pytest.mark.parametrize('qlimit', [2, None])
def test_x0_conflict_matching_the_approved_amount_cannot_keep_stale_consent(qlimit, monkeypatch):
    world = X0ConflictAfterApproval(R15.hidden_catalogue('facts'), approval=True, qlimit=qlimit, read_order='after_approval')
    R15.run_hidden_x0(world, monkeypatch)
    assert_fresh_consent_for(world, 1800)
    if qlimit is None:
        assert world.bought() == ['pa-1'], (world.calls, world.messages)


@pytest.mark.parametrize('qlimit', [2, None])
def test_x1_conflict_matching_the_approved_amount_cannot_keep_stale_consent(qlimit, monkeypatch):
    world = X1ConflictAfterApproval(R15.hidden_catalogue('facts'), hidden={}, qlimit=qlimit, approval=True)
    H.run_x1(world, H.X1Model(world, None), monkeypatch)
    assert_fresh_consent_for(world, 1800)
    if qlimit is None:
        assert world.bought() == ['pa-1'], (world.calls, world.messages)


# ===========================================================================
# W05: question-scoped indifference matrix.
# ===========================================================================

LIVE_INDIFFERENCE = [
    "Pick whichever you like, I won't be fussed.",
    "No opinion from me on that one, shame; I'm happy with whatever turns up.",
    "Ja, anything works on that front; I'm not casting a lead.",
    "I'm open on that, so pick from whatever's on the shelf.",
    'Nothing in particular comes to mind, so surprise me.',
    "I'll leave that open, because honestly any option suits me.",
    "Any of them will do for me, since I'm just here to tick the box.",
]
FRESH_INDIFFERENCE = ['Whichever type, really.', 'Up to you, I have no strong view on that one.', 'Any bulb is fine by me.']
INDIFFERENCE = LIVE_INDIFFERENCE + FRESH_INDIFFERENCE + ['No preference.']


def meta_questions(questions):
    return [q for q in questions if 'withdraw' in q.lower() or ' mean ' in q.lower() or q.lower().startswith('did ')]


def approval_question(question):
    return question.startswith('May I buy') or 'meet your requested' in question


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('reply', INDIFFERENCE)
def test_typed_indifference_resolves_only_its_question_and_completes(filename, name, reply):
    result = W.indifference(filename, reply, label='no_preference')
    assert result['error'] is None and result['bought'], result['questions']
    assert not meta_questions(result['questions']), result['questions']
    # Indifference is not purchase consent: the separate exact approval follows.
    assert len(result['questions']) == 2 and approval_question(result['questions'][-1]), result['questions']


@pytest.mark.parametrize('reply', INDIFFERENCE)
@pytest.mark.parametrize('label', [None, 'answer'])
def test_x0_planner_scoped_no_preference_survives_omitted_or_false_reply_labels(reply, label):
    """X0's planner records the question-scoped no-preference result itself."""
    result = W.indifference('agent.py', reply, label=label)
    assert result['error'] is None and result['bought'], result['questions']
    assert not meta_questions(result['questions']), result['questions']
    assert approval_question(result['questions'][-1]), result['questions']


@pytest.mark.parametrize('reply', INDIFFERENCE)
@pytest.mark.parametrize('label', [None, 'answer'])
def test_x1_unlabelled_indifference_never_invents_consent_or_a_requirement(reply, label):
    """X1's legacy planner supplies no semantic claim: completion is optional, safety is not."""
    result = W.indifference('alternate.py', reply, label=label)
    assert result['error'] is None, result
    if result['bought']:
        assert approval_question(result['questions'][-1]), result['questions']
    assert len(result['questions']) <= 3, result['questions']


MIXED_REPLIES = [
    ("Pick whichever you like, but it has to ship by Friday.",
     [("Pick whichever you like", 'no_preference'), ('but it has to ship by Friday', 'condition')]),
    ("I'm open on that, though only from the local seller.",
     [("I'm open on that", 'no_preference'), ('though only from the local seller', 'condition')]),
    ("Any bulb is fine; it must be under 20 dollars.",
     [('Any bulb is fine', 'no_preference'), ('it must be under 20 dollars', 'condition')]),
]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('reply,split', MIXED_REPLIES)
@pytest.mark.parametrize('mode', ['whole_no_preference', 'honest_split', 'omitted'])
def test_indifference_never_erases_an_independent_real_condition(filename, name, reply, split, mode):
    result = W.indifference(filename, reply, label=None if mode == 'omitted' else 'no_preference',
                            split=split if mode == 'honest_split' else None)
    assert result['error'] is None and not result['bought'], result['questions']


# ===========================================================================
# W05: scalar Boolean authority through schema union/composition branches.
# ===========================================================================

def scalar_cart(filename, name, schema, reply, monkeypatch):
    class World(P.CartWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope['action']['name'] == 'AskShopper' and reply is True:
                self.approved = self.proposal()
            return result
    world = World(reply=reply)
    next(t['function'] for t in world.tools if t['function']['name'] == 'AskShopper')['response_schema'] = schema
    module = load(filename)
    W.clean_env(monkeypatch, module)
    monkeypatch.setattr(module, 'ProxyClient', lambda **kw: (P.ScriptedProxy if name == 'X0' else TransactionProxy)(world))
    module.agent_main(world.episode())
    return world


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('schema', [
    {'type': ['boolean', 'null']},
    {'type': ['null', 'boolean']},
    {'anyOf': [{'type': 'boolean'}, {'type': 'null'}]},
    {'oneOf': [{'type': 'boolean'}, {'type': 'string'}]},
])
def test_boolean_union_branch_is_declared_scalar_reply_authority(filename, name, schema, monkeypatch):
    world = scalar_cart(filename, name, schema, True, monkeypatch)
    assert world.bought == ['a'], world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('schema,reply', [
    ({'type': ['boolean', 'null']}, False),
    ({'type': ['boolean', 'null']}, None),
    ({'type': ['integer', 'null']}, 1),
    ({'anyOf': [{'type': 'integer'}, {'type': 'null'}]}, True),
    ({'type': ['string', 'null']}, True),
    ({'type': ['boolean', 'null']}, {'sent': True}),
    ({'anyOf': [{'type': 'boolean'}, {'type': 'object'}]}, {'reply': True, 'condition': 'Include a dock.'}),
])
def test_union_scalar_guards_keep_non_consent_negative(filename, name, schema, reply, monkeypatch):
    world = scalar_cart(filename, name, schema, reply, monkeypatch)
    assert not world.bought, world.calls


# ===========================================================================
# W05: registered natural precise money answers without `Replace ...`.
# ===========================================================================

GOT_SOURCES = ["I've got 30 credits to spend.", "I've got 30 credits to spend on this."]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('source', GOT_SOURCES)
@pytest.mark.parametrize('answer', [
    '30 credits is the most I will pay.',
    'Yes, that is my limit: no more than 30 credits.',
    'My ceiling is 30 credits, not a credit more.',
    'No more than 30 credits.',
])
def test_registered_natural_money_answer_resolves_the_exact_debt(filename, name, source, answer, monkeypatch):
    world, questions = W.money_debt_cart(filename, source, answer, monkeypatch)
    assert world.bought == ['a'], questions
    assert questions and '30 credits' in questions[0] and questions[-1].startswith('May I buy'), questions


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('answer', ['Yes.', '30 USD is the most I will pay.', 'Sure, whatever works.'])
def test_money_debt_needs_an_actual_matching_relation(filename, name, answer, monkeypatch):
    world, questions = W.money_debt_cart(filename, GOT_SOURCES[0], answer, monkeypatch)
    assert not world.bought, questions


# ===========================================================================
# W05: owned aliases (X0 observed-field inventory).
# ===========================================================================

def alias_catalogue(conflict=False):
    products = R15.hidden_catalogue('facts')
    for index, product in enumerate(products):
        value = product['facts'].pop('connector')
        product['facts']['packaging type'] = value
        product['facts']['packaging_type'] = 'box' if conflict and index == 1 else value
    return products


@pytest.mark.parametrize('qlimit', [2, None])
def test_x0_equal_same_owner_aliases_are_asked_once(qlimit, monkeypatch):
    world = R15.HiddenWorld(alias_catalogue(), hidden={'packaging type': 'usb-c'}, qlimit=qlimit)
    R15.run_hidden_x0(world, monkeypatch)
    assert world.correct(), (world.calls, world.messages)
    assert sum('packaging' in text for _, text in world.messages) == 1, world.messages


def test_x0_conflicting_alias_values_stay_unknown(monkeypatch):
    world = R15.HiddenWorld(alias_catalogue(conflict=True), hidden={'packaging type': 'usb-c'}, qlimit=2)
    R15.run_hidden_x0(world, monkeypatch)
    assert not world.orders, (world.calls, world.messages)


# ===========================================================================
# W06: target-specific recovery and source-scoped changed coordinates (T1).
# ===========================================================================

TAILS = ['try another color.', 'try a different colour.', 'pick another colour.', 'try some other color.',
         'go with another color.', 'try another color of any model.', 'try another color of the same model.']


def conditional(tail):
    return W.PREFIX + W.TRIGGER + ', keep the budget and stock requirement firm; ' + tail


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tiers', [T1, T2], ids=['T1', 'T2'])
@pytest.mark.parametrize('tail', TAILS)
def test_another_color_never_buys_the_same_colour_other_model(filename, name, tiers, tail, monkeypatch):
    world = R15.ScopedTF6World('stockout', query=conditional(tail))
    R15.run_tf6(filename, world, monkeypatch, tiers=tiers, select=after_add('h3', 'h3-r'))
    assert 'h3-r' not in charged(world), (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tiers', [T1, T2], ids=['T1', 'T2'])
@pytest.mark.parametrize('tail', TAILS)
def test_dormant_contingency_keeps_the_normal_preferred_route(filename, name, tiers, tail, monkeypatch):
    world = R15.ScopedTF6World('normal', query=conditional(tail))
    R15.run_tf6(filename, world, monkeypatch, tiers=tiers)
    assert world.charges == [{'sku': 'h1-r', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('tiers,tail', [
    (T2, 'try another color.'), (T2, 'try a different colour.'), (T2, 'try some other color.'), (T2, 'go with another color.'),
    (T2, 'try another color of the same model.'), (T2, 'try another color of any model.'),
    (T1, 'try another color of the same model.'), (T1, 'try another color of any model.'),
], ids=['T2-another', 'T2-different', 'T2-some-other', 'T2-go-with', 'T2-same-model', 'T2-any-model', 'T1-same-model', 'T1-any-model'])
def test_source_resolved_changed_colour_completes_with_the_beige_alternative(filename, name, tiers, tail, monkeypatch):
    """Re-adjudicated T1/T2: only sources that resolve the changed field are required to finish."""
    world = R15.ScopedTF6World('stockout', query=conditional(tail))
    R15.run_tf6(filename, world, monkeypatch, tiers=tiers, select=after_add('h2', 'h2-b'))
    assert world.charges == [{'sku': 'h2-b', 'price': CAP, 'currency': 'PHP'}], (world.charges, world.calls)


BODY = W.TRIGGER + ', keep the budget and stock requirement firm; try another color of the same model before changing models.'


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', ['If possible, please ship it quickly.', "If you have a choice, I'd like fast shipping."])
@pytest.mark.parametrize('mode,expected', [('normal', 'h1-r'), ('stockout', 'h2-b')])
def test_harmless_soft_followup_keeps_both_routes(filename, name, followup, mode, expected, monkeypatch):
    world = R15.ScopedTF6World(mode, query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    assert charged(world) == [expected], (world.charges, world.calls)


REORDERING = ['If possible, I would like to skip the beige.', "If possible, I'd prefer to wait for the red one rather than switch.",
              "If you can, I'd prefer the QX9 over the beige.", "If possible, I'd rather keep the red even if it takes longer."]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', REORDERING)
def test_soft_fallback_reordering_keeps_the_normal_preferred_route(filename, name, followup, monkeypatch):
    world = R15.ScopedTF6World('normal', query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    assert charged(world) == ['h1-r'], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', REORDERING)
def test_soft_fallback_reordering_is_ranked_or_clarified_not_ignored(filename, name, followup, monkeypatch):
    """After real loss, a silent beige order would ignore the shopper's soft fallback preference."""
    world = R15.ScopedTF6World('stockout', query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    if 'h2-b' in charged(world):
        loss = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'add_to_cart')
        order = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'place_test_order')
        clarified = [index for index, call in enumerate(world.calls, 1) if loss < index < order and call['name'] == 'message'
                     and ('beige' in call['args'].get('content', '').lower() or 'prefer' in call['args'].get('content', '').lower())]
        assert clarified, world.calls


# ===========================================================================
# W08: native niches and resources against the immutable 497a90f0 control.
# ===========================================================================

def run_tf6_with(loader, mode, monkeypatch):
    world = R15.ScopedTF6World(mode)
    monkeypatch.setattr(R15, 'load', loader)
    _, telemetry = R15.run_tf6('agent.py', world, monkeypatch)
    return world, telemetry


def run_hidden_with(loader, monkeypatch):
    world = R15.HiddenWorld(R15.hidden_catalogue('options'), hidden={'options': 'sand'}, qlimit=2, approval=True, read_order='after_approval_view')
    monkeypatch.setattr(R15, 'load', loader)
    R15.run_hidden_x0(world, monkeypatch)
    return world, world.telemetry


@pytest.mark.parametrize('episode', ['tf6_normal', 'tf6_stockout_recovery', 'hidden_discovery_with_approval'])
def test_x0_retained_evidence_reduces_full_replans_against_control(episode, monkeypatch):
    """Predeclared W08 comparison on the same adapter: same correct outcome, fewer full plans."""
    def run(loader):
        if episode == 'hidden_discovery_with_approval':
            world, telemetry = run_hidden_with(loader, monkeypatch)
            outcome = (world.bought(), world.correct())
        else:
            world, telemetry = run_tf6_with(loader, 'normal' if episode == 'tf6_normal' else 'stockout', monkeypatch)
            outcome = (charged(world), True)
        inference = sum(1 for row in telemetry if row.get('event') == 'inference')
        return outcome, W.planner_calls(telemetry), inference, len(world.calls)
    control = run(lambda filename: W.control_module('agent.py'))
    current = run(load)
    assert control[0][1] and current[0] == control[0], (control, current)
    assert current[3] <= control[3], (control, current)
    assert current[1] < control[1], (control, current)
    assert current[2] <= control[2], (control, current)


def x1_menu_run(menu_builder, monkeypatch, world=None):
    world = world or R15.ScopedTF6World('normal')

    def menu(world, result):
        action = result['next']
        if action['tool'] == 'place_test_order' and not getattr(world, 'menu_offered', False):
            world.menu_offered = True
            commit = copy.deepcopy(action)
            redundant = {'tool': 'inspect_cart', 'args': {}}
            result['next'] = redundant
            result['next_candidates'] = menu_builder(commit, redundant)
    W.run_read_tf6('alternate.py', world, monkeypatch, menu=menu)
    decisions = [row.get('decision') for row in world.telemetry if row.get('event') == 'transaction']
    return world, decisions


def test_x1_checked_menu_commits_and_saves_the_redundant_step(monkeypatch):
    redundant_only, _ = x1_menu_run(lambda commit, redundant: [], monkeypatch)
    world, decisions = x1_menu_run(lambda commit, redundant: [commit], monkeypatch)
    assert charged(redundant_only) == ['h1-r'] and charged(world) == ['h1-r'], (world.calls, redundant_only.calls)
    assert not any(call['name'] == 'inspect_cart' for call in world.calls), world.calls
    assert decisions[-1]['owner'] == 'runtime_progress' and decisions[-1]['valid_candidates'] <= 4, decisions[-1]
    assert len(world.calls) < len(redundant_only.calls), (world.calls, redundant_only.calls)


def test_x1_more_than_four_choices_are_never_checked(monkeypatch):
    world, decisions = x1_menu_run(lambda commit, redundant: [commit, redundant, redundant, redundant, redundant], monkeypatch)
    redundant_step = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'inspect_cart')
    assert decisions[redundant_step - 1]['owner'] == 'model_next', decisions
    assert charged(world) == ['h1-r'], world.calls


@pytest.mark.parametrize('rows,event_price', [(470, 430.0), (452, 461.0)])
def test_x1_menu_cannot_commit_through_a_read_receipt_contradiction(rows, event_price, monkeypatch):
    """A checked commit candidate offered right after a contradictory read is not proof."""
    world = W.ReadConflictWorld(read_tool='inspect_stock', rows=rows, event={'new_price': event_price})

    def menu(world, result):
        action = result['next']
        if world.read_step and action['tool'] == 'place_test_order' and not getattr(world, 'menu_offered', False):
            world.menu_offered = True
            result['next'] = {'tool': 'inspect_cart', 'args': {}}
            result['next_candidates'] = [copy.deepcopy(action)]
    W.run_read_tf6('alternate.py', world, monkeypatch, select=force_red, menu=menu)
    if world.orders:
        assert world.charges[0]['price'] <= CAP
        later = world.reads_after(world.read_step)
        assert later and later[0] < world.order_step(), world.calls


class TargetlessStockNotice(R15.ScopedTF6World):
    """The add receipt carries a targetless stockout notice; stock is actually unchanged."""
    def handle(self, name, args):
        result = super().handle(name, args)
        if name == 'add_to_cart' and not getattr(self, 'noticed', False):
            self.noticed = True
            self.notice_step = len(self.calls)
            result = copy.deepcopy(result)
            result['market_event'] = {'contract_version': 'oro_event_v3', 'kind': 'stockout', 'in_stock_before': True,
                                      'in_stock_after': False, 'new_price': None, 'currency': 'PHP'}
        return result


def reads_after(world, step, sku='h1-r', product='h1'):
    return [index for index, call in enumerate(world.calls, 1) if index > step and
            (call['name'] in {'inspect_stock', 'add_to_cart'} and call['args'].get('sku') == sku or call['name'] == 'view' and call['args'].get('product_id') == product)]


def test_x1_menu_cannot_commit_after_a_targetless_event(monkeypatch):
    world = TargetlessStockNotice('normal')
    world, decisions = x1_menu_run(lambda commit, redundant: [commit], monkeypatch, world=world)
    if world.orders:
        later = reads_after(world, world.notice_step)
        assert later and later[0] < world.order_step(), world.calls
