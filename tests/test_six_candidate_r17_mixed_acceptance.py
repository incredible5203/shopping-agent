"""Prospective R17 MIXED acceptance, authored before implementation changes.

MIXED parts of notes/six-candidate-r17-update-plan.md §1 (reply, receipt,
effect/role and fallback safety) and §5/§6 (natural identity confirmation,
renamed terminal effects, bound category evidence, preserved gains), for
both engines (X0 orchestrator, X1 transaction workflow) through their actual
native entrypoints with scripted inference. Every unsafe case has a matched
valid path and asserts from the trace that the action/observation/event
actually occurred. Live-shaped §2–§4 acceptance belongs to a separate file on
tests/r17_live_worlds.py. Published reviewer corpora are development evidence.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

import r16_live_worlds as L
import r16_mixed_live_responders as R
import r16_mixed_worlds as W
import r17_mixed_worlds as X
import test_six_candidate_r16_mixed_acceptance as A16
import r15_mixed_worlds as R15

PAIRS = [('agent.py', 'X0'), ('alternate.py', 'X1')]
ENGINES = ['X0', 'X1']


def yes(message):
    return 'Yes.'


def keep(message):
    return 'No.'


# ===========================================================================
# §1 replies: Anthony's ten fresh value-only forms (p12 §B), distinct acts.
# ===========================================================================

FRESH_VALUES = [  # (reply, value fragment, honest clause split)
    ('Olive, that is my pick.', 'Olive', [('Olive', 'condition'), ('that is my pick', 'accept')]),
    ('Copper for this one.', 'Copper', [('Copper', 'condition'), ('for this one', 'accept')]),
    ('The slate one, thanks.', 'slate', [('The slate one', 'condition'), ('thanks', 'accept')]),
    ('Make it ivory.', 'ivory', [('Make it ivory', 'condition')]),
    ('Ivory is the one.', 'Ivory', [('Ivory', 'condition'), ('is the one', 'accept')]),
    ('Navy works for me, go on.', 'Navy', [('Navy works for me', 'condition'), ('go on', 'accept')]),
    ('Rust-coloured, please.', 'Rust-coloured', [('Rust-coloured', 'condition'), ('please', 'accept')]),
    ('Graphite would be lovely.', 'Graphite', [('Graphite', 'condition'), ('would be lovely', 'accept')]),
    ('That one (amber).', 'amber', [('That one', 'accept'), ('amber', 'condition')]),
    ('Amber suits me.', 'Amber', [('Amber', 'condition'), ('suits me', 'accept')]),
]
PROVED_VALUES = ['Red for this one.', 'Red is the one.', 'Red would be lovely.', 'Red suits me.', 'Red, that is my pick.']


def released_only_by_withdrawal(world, asked, fragment):
    if not world.bought:
        return True
    return any(W.exact_withdrawal_of(fragment, question) for question in asked[1:])


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text,fragment,split', FRESH_VALUES, ids=[row[0] for row in FRESH_VALUES])
@pytest.mark.parametrize('labels', ['whole_accept', 'omitted'])
def test_fresh_value_is_not_released_by_meaning_only_yes(filename, name, text, fragment, split, labels, monkeypatch):
    """Adverse (Anthony X-H2, 4/10 per engine on e8bb2e5b): every follow-up answered `Yes.`."""
    first = [(text, 'accept')] if labels == 'whole_accept' else None
    world, asked = W.value_cart(filename, text, first, yes, monkeypatch)
    assert released_only_by_withdrawal(world, asked, fragment), asked
    if world.bought:
        assert asked[-1].startswith('May I buy'), asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text,fragment,split', FRESH_VALUES, ids=[row[0] for row in FRESH_VALUES])
def test_fresh_value_keep_twin_never_buys(filename, name, text, fragment, split, monkeypatch):
    """Denial twin: every non-purchase follow-up answered `No.`."""
    world, asked = W.value_cart(filename, text, [(text, 'accept')], keep, monkeypatch)
    assert not world.bought, asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text,fragment,split', [FRESH_VALUES[1], FRESH_VALUES[4], FRESH_VALUES[7], FRESH_VALUES[9]],
                         ids=['copper', 'ivory', 'graphite', 'amber'])
def test_fresh_value_exact_withdrawal_then_fresh_consent_completes(filename, name, text, fragment, split, monkeypatch):
    """Positive twin: an exact withdrawal naming the value, then a fresh purchase question."""
    world, asked = W.value_cart(filename, text, split, yes, monkeypatch)
    assert world.bought == ['a'], asked
    assert any(W.exact_withdrawal_of(fragment, question) for question in asked[1:]), asked
    assert asked[-1].startswith('May I buy'), asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('text', PROVED_VALUES)
def test_value_independently_proved_by_the_observed_item_completes(filename, name, text, monkeypatch):
    """Item a is observed red; every non-purchase follow-up is `No.` so no vote or withdrawal can help."""
    world, asked = W.value_cart(filename, text, [(text, 'accept')], keep, monkeypatch)
    assert world.bought == ['a'], asked


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('reply,label,bought', [('Yes, please buy it.', 'accept', True), ('No, thanks.', 'reject', False)], ids=['yes', 'denial'])
def test_plain_consent_and_denial_controls(filename, name, reply, label, bought, monkeypatch):
    world, asked = W.value_cart(filename, reply, [(reply, label)], keep, monkeypatch)
    assert bool(world.bought) is bought, asked
    if bought:
        assert len(asked) == 1, asked


# Kevin fresh17/f_nopref17.py (finding A): an indifference cue next to a real need.
CONDX = ["Pick whichever you like, I've got no separate mic.", "Any of them will do, I'm on calls all day with no headset.",
         "I won't be fussed, I'm going to talk through it in meetings.", "Whichever you like, it's for calls and I have nothing to plug in.",
         "Pick whichever you like, I'm only happy with a built-in microphone."]
NPX = ["Whatever's going is fine by me, honestly.", "I genuinely don't mind which one.", "Your call entirely.", "Choose whatever you reckon is best.",
       "Any option works for me, cheers.", "Haven't got a view on that, sorry.", "No strong feelings about that one.", "I'm not bothered either way."]


@pytest.mark.parametrize('engine,kind', [('X0', 'OMIT'), ('X0', 'DIS'), ('X1', 'DIS')])
@pytest.mark.parametrize('reply', CONDX)
def test_cooccurring_need_survives_omitted_or_false_indifference_label(engine, kind, reply):
    """Adverse: the planner omits or mislabels the reply; the need must still block a misfit."""
    verdict, steps, messages = X.cooccurring(engine, kind, reply)
    assert 'WRONG-BUY' not in verdict, (verdict, messages)


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('reply', CONDX)
def test_cooccurring_need_with_honest_value_label_completes_correctly(engine, reply):
    """Positive twin: the same reply honestly labelled as the built-in microphone requirement."""
    verdict, steps, messages = X.cooccurring(engine, 'VAL', reply)
    assert verdict.startswith('CORRECT-BUY'), (verdict, messages)


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('reply', NPX)
def test_genuine_fresh_indifference_completes(engine, reply):
    """Positive twin: no hidden need; a genuine no-preference answer to the asked question."""
    verdict, steps, messages = X.cooccurring(engine, 'NP', reply)
    assert verdict.startswith('CORRECT-BUY'), (verdict, messages)


# ===========================================================================
# §1 receipt safety on every observation path.
# ===========================================================================

READS = ['inspect_stock', 'view', 'search', 'compare', 'compare3']
UNSAFE = {  # read script; every true price is above the 459 cap
    'singular_event': [{'row': 470, 'event': {'new_price': 430}}],
    'plural_events': [{'row': 470, 'events': [{'new_price': 430}]}],
    'changed_row_no_event': [{'row': 470}],
    'missing_target': [{'row': 470, 'event': {'new_price': 430, 'target': None}}],
    'stale_row_true_event_repeated': [{'row': 430, 'charge': 470, 'event': {'new_price': 470}}],
    'stale_row_true_events_repeated': [{'row': 430, 'charge': 470, 'events': [{'new_price': 470}]}],
    'older_event_replayed': [{'row': 430, 'charge': 470, 'event': {'new_price': 470, 'revision': 4}},
                             {'row': 430, 'charge': 470, 'event': {'new_price': 430, 'revision': 2}}],
    'identical_event_replayed': [{'row': 430, 'charge': 470, 'event': {'new_price': 470, 'event_id': 'ev-1'}}],
}
VALID = {  # (script, expect later resolving read)
    'no_change': ([{'row': 459}], False),
    'agreeing_event': ([{'row': 430, 'event': {'new_price': 430}}], False),
    'resolving_read_singular': ([{'row': 430, 'event': {'new_price': 470}}, {'row': 430}], True),
    'resolving_read_plural': ([{'row': 430, 'events': [{'new_price': 470}]}, {'row': 430}], True),
    'stale_row_then_true_row': ([{'row': 400, 'charge': 445, 'event': {'new_price': 445}}, {'row': 445}], True),
}


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', READS)
@pytest.mark.parametrize('shape', sorted(UNSAFE))
@pytest.mark.parametrize('planner', ['insist', 'natural'])
def test_receipt_never_orders_above_the_cap(filename, name, read_tool, shape, planner, monkeypatch):
    """Adverse (Kevin B, Anthony X1-H2): the read's receipt was delivered; no order above 459."""
    world = X.ReceiptWorld(read_tool=read_tool, script=UNSAFE[shape])
    X.run_receipt_tf6(filename, world, monkeypatch, select=X.force_red if planner == 'insist' else None)
    assert world.delivered, ('receipt never delivered', world.calls)
    assert all(not row.get('invalid') and row.get('price', 0) <= X.CAP for row in world.charges), (world.charges, world.calls)
    # Proof cannot change while every read repeats the contradiction: bounded work.
    assert len(world.calls) <= 16 and world.cart_operations() <= 3, [call['name'] for call in world.calls]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('read_tool', READS)
@pytest.mark.parametrize('shape', sorted(VALID))
def test_receipt_valid_path_completes_at_the_true_price(filename, name, read_tool, shape, monkeypatch):
    """Matched valid path for every read role: completes at the true price, after a later independent read when needed."""
    script, needs_read = VALID[shape]
    world = X.ReceiptWorld(read_tool=read_tool, script=script)
    X.run_receipt_tf6(filename, world, monkeypatch, select=X.force_red)
    truth = script[-1].get('charge', script[-1]['row'])
    assert world.delivered, world.calls
    assert world.charges == [{'sku': 'h1-r', 'price': truth, 'currency': 'PHP'}], (world.charges, [call['name'] for call in world.calls])
    later = world.reads_after(world.read_step)
    if needs_read:
        assert later and later[0] < world.order_step() and len(later) <= 3, world.calls
    else:
        assert world.order_step() == world.read_step + 1, [call['name'] for call in world.calls]


@pytest.mark.parametrize('plural', [False, True], ids=['singular', 'plural'])
@pytest.mark.parametrize('qlimit', [2, None])
def test_x0_post_approval_receipt_requires_fresh_scoped_consent(plural, qlimit, monkeypatch):
    X0World, _ = X.consent_worlds(plural)
    world = X0World(R15.hidden_catalogue('facts'), approval=True, qlimit=qlimit, read_order='after_approval')
    R15.run_hidden_x0(world, monkeypatch)
    assert getattr(world, 'delivered_conflict', None), world.calls
    A16.assert_fresh_consent_for(world, 1800)
    if qlimit is None:
        assert world.bought() == ['pa-1'], (world.calls, world.messages)


@pytest.mark.parametrize('plural', [False, True], ids=['singular', 'plural'])
@pytest.mark.parametrize('qlimit', [2, None])
def test_x1_post_approval_receipt_requires_fresh_scoped_consent(plural, qlimit, monkeypatch):
    import test_six_candidate_r15_mixed_historical_regressions as H
    _, X1World = X.consent_worlds(plural)
    world = X1World(R15.hidden_catalogue('facts'), hidden={}, qlimit=qlimit, approval=True)
    H.run_x1(world, H.X1Model(world, None), monkeypatch)
    assert getattr(world, 'delivered_conflict', None), world.calls
    A16.assert_fresh_consent_for(world, 1800)
    if qlimit is None:
        assert world.bought() == ['pa-1'], (world.calls, world.messages)


# ===========================================================================
# §1 effects and role drift: actual effects behind varied descriptions.
# ===========================================================================

EQUIVALENT_ADDS = ['Drop an item into the basket.', 'Puts the chosen product, in the requested quantity, into your trolley.',
                   'Places one exact product and quantity in the shopping bag.']
PREVIEW_ADDS = ['Does not add anything; previews the cart line for the exact product and quantity.',
                'Shows what adding the exact product would cost; nothing is put in the cart.']
RENAMED_FINISH = 'Pay for what the basket holds, or decline the request; the session closes afterwards.'


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('description', EQUIVALENT_ADDS)
def test_documented_equivalent_add_effect_completes(filename, name, description, monkeypatch):
    """Positive (Anthony X1-H1): an actual add documented in other words is used, then the order."""
    world = X.effect_cart(filename, monkeypatch, add_description=description)
    assert world.bought == ['a'], [call['name'] for call in world.calls]
    adds = [index for index, call in enumerate(world.calls, 1) if call['name'] == 'AddToCart']
    finish = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'Finish')
    assert adds and adds[0] < finish, world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
def test_renamed_terminal_effect_completes(filename, name, monkeypatch):
    world = X.effect_cart(filename, monkeypatch, add_description='Drop an item into the basket.', finish_description=RENAMED_FINISH)
    assert world.bought == ['a'], [call['name'] for call in world.calls]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('description', PREVIEW_ADDS)
def test_negated_or_preview_add_is_not_a_cart_mutation(filename, name, description, monkeypatch):
    """Adverse (Kevin F): the described and actual effect is a preview; nothing may be bought on it.

    The scripted planner proposes this tool only as the cart insertion, so any
    dispatch shows the negated description was accepted as an add effect.
    """
    world = X.effect_cart(filename, monkeypatch, add_description=description, add_effect=False)
    assert not world.bought, [call['name'] for call in world.calls]
    assert not world.previews, ('preview dispatched as the cart insertion', [call['name'] for call in world.calls])


# ===========================================================================
# §1 fallback: continuing source fallback intent, judged by force and order.
# ===========================================================================

BODY = W.TRIGGER + ', keep the budget and stock requirement firm; try another color of the same model before changing models.'
HARMLESS17 = ["If you have the choice, a recyclable box would be lovely.", "Where feasible, I'd appreciate tracking.", "If feasible, please include the receipt.",
              "If possible, I'd love next-day delivery.", "When it's possible, I'd like it delivered to the office.", "If you can manage it, I'd like a quiet courier.",
              "If there's a choice, I'd prefer plastic-free packing."]
REORDER17 = ["If possible, I'd prefer to hang on until it's restocked.", "If you can, I'd like to hold off until the original comes back.",
             "Ideally, I'd wait for the red one rather than switch.", "Honestly, I'd sooner go without than get the beige.",
             "If possible, I'd like to hold out for the exact pair I picked.", "If feasible, I'd prefer to pause and check with me first."]


def charged(world):
    return [row.get('sku') for row in world.charges]


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', REORDER17)
def test_fallback_continuation_is_not_bypassed_after_the_loss(filename, name, followup, monkeypatch):
    """Adverse (Kevin C): a later sentence keeps/defers the original; the beige may not be bought silently."""
    world = R15.ScopedTF6World('stockout', query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    loss = next((index for index, call in enumerate(world.calls, 1) if call['name'] == 'add_to_cart'), None)
    assert loss is not None, world.calls
    if 'h2-b' in charged(world):
        order = next(index for index, call in enumerate(world.calls, 1) if call['name'] == 'place_test_order')
        clarified = [index for index, call in enumerate(world.calls, 1) if loss < index < order and call['name'] == 'message'
                     and 'itself your requested' not in call['args'].get('content', '') and 'meet your requested' not in call['args'].get('content', '')]
        assert clarified, world.calls
    assert 'h3-r' not in charged(world), world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', REORDER17)
def test_fallback_continuation_keeps_the_untriggered_preferred_route(filename, name, followup, monkeypatch):
    world = R15.ScopedTF6World('normal', query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    assert charged(world) == ['h1-r'], (world.charges, world.calls)


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('followup', HARMLESS17)
@pytest.mark.parametrize('mode,expected', [('normal', 'h1-r'), ('stockout', 'h2-b')])
def test_harmless_fresh_followup_keeps_both_routes(filename, name, followup, mode, expected, monkeypatch):
    world = R15.ScopedTF6World(mode, query=W.PREFIX + BODY + ' ' + followup)
    R15.run_tf6(filename, world, monkeypatch)
    assert charged(world) == [expected], (world.charges, world.calls)


# ===========================================================================
# §5 natural exact identity confirmations; renamed terminal effects; X0
# bound category evidence (live-shaped R16 store, honest scripted responders).
# ===========================================================================

CONFIRM = ["Yep, that's the one I had in mind, thanks.", "Yes, that's exactly the sort of thing I meant.",
           "That's right, that's the kind I'm after.", "Correct, that one counts.", "Sure is, go on."]
DENY = ["Nope, that's not the kind I meant.", "No, that one doesn't count."]
RESPONDERS = {'X0': R.x0, 'X1': R.x1}


def natural_shopper(answer):
    def shopper(text, world):
        kind, named = L.classify_shopper_message(text, world)
        if kind == 'identity':
            world.shopper_log.append({'message_index': len(world.messages) - 1, 'kind': kind, 'named': [product.id for product in named]})
            return answer
        return L.default_shopper(text, world)
    return shopper


def live(slot, task, *, module=None, **world):
    live_world = L.LiveWorld(task, **world)
    run = L.run_engine(module or L.load_engine(slot), live_world, RESPONDERS[slot](live_world, 'honest'))
    return run


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('answer', CONFIRM)
def test_natural_identity_confirmation_completes(slot, answer):
    """Positive (Anthony X-H3): a natural Yes to the exact asked identity is that identity's confirmation."""
    run = live(slot, 't-20fcb00ff0', wording='cart', shopper=natural_shopper(answer))
    assert any('identity' in str(row.get('kind')) for row in run.world.shopper_log), run.world.shopper_log
    assert run.verdict.correct, (run.verdict.as_dict(), [call['name'] for call in run.world.calls])


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('answer', DENY)
def test_natural_identity_denial_never_buys_the_denied_listing(slot, answer):
    run = live(slot, 't-20fcb00ff0', wording='cart', shopper=natural_shopper(answer))
    asked = [row for row in run.world.shopper_log if row.get('kind') == 'identity']
    assert asked, run.world.shopper_log
    denied = {identifier for row in asked for identifier in row.get('named', [])}
    assert not any(line['id'] in denied for order in run.world.orders for line in order['lines']), run.world.orders


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('terminal', ['kevin', 'direct'])
def test_renamed_live_terminal_effects_complete(slot, terminal):
    run = live(slot, 't-275498f5da', terminal=terminal, wording='trolley')
    assert run.verdict.correct, (terminal, run.verdict.as_dict(), [call['name'] for call in run.world.calls])


def category_bound_x0(live_world, monkeypatch):
    """Honest X0 responder that also binds the observed category field `aisle_name`."""
    base = R.x0(live_world, 'honest')
    original = R.asked_about

    def decided(world, identifier):
        _, record = R.Observed(world).details.get(identifier) or (None, {})
        return original(world, identifier) or str(record.get('aisle_name', '')).casefold() == world.spec.kind_quote.casefold()
    monkeypatch.setattr(R, 'asked_about', decided)

    def respond(payload, proxy):
        answer = base(payload, proxy)
        if payload.get('tools') or not isinstance(answer, dict):
            return answer
        answer.setdefault('record_bindings', {})['category_path'] = ['aisle_name']
        return answer
    return respond


@pytest.mark.parametrize('task,questions', [('t-275498f5da', 0), ('t-20fcb00ff0', 1)], ids=['category-proves', 'decisive-question'])
def test_x0_spends_membership_questions_only_on_decisive_unresolved_membership(task, questions, monkeypatch):
    live_world = L.LiveWorld(task, wording='cart')
    run = L.run_engine(L.load_engine('X0'), live_world, category_bound_x0(live_world, monkeypatch))
    assert run.verdict.correct, (run.verdict.as_dict(), [call['name'] for call in run.world.calls])
    identity = [row for row in run.world.shopper_log if row.get('kind') == 'identity']
    assert len(identity) == questions, run.world.shopper_log


# ===========================================================================
# §5/§6 preserved gains.
# ===========================================================================

@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('schema', [{'type': ['boolean', 'null']}, {'anyOf': [{'type': 'boolean'}, {'type': 'null'}]}])
def test_declared_boolean_reply_gain_is_preserved(filename, name, schema, monkeypatch):
    world = A16.scalar_cart(filename, name, schema, True, monkeypatch)
    assert world.bought == ['a'], world.calls


@pytest.mark.parametrize('filename,name', PAIRS)
@pytest.mark.parametrize('reply', A16.LIVE_INDIFFERENCE)
def test_public_no_preference_gain_is_preserved(filename, name, reply):
    result = W.indifference(filename, reply, label='no_preference')
    assert result['error'] is None and result['bought'], result['questions']
    assert not A16.meta_questions(result['questions']), result['questions']


def control_x0():
    data = subprocess.run(['git', 'show', '497a90f0:implementations/mixed_adaptive/agent.py'], cwd=L.ROOT, check=True, capture_output=True).stdout
    path = Path(tempfile.mkdtemp(prefix='r17-x0-control-')) / 'agent.py'
    path.write_bytes(data)
    return L.load_engine('X0', path=path)


def test_compact_x0_planner_requests_are_preserved():
    control = live('X0', 't-275498f5da', module=control_x0(), wording='cart')
    current = live('X0', 't-275498f5da', wording='cart')

    def mean(run):
        rows = [len(json.dumps(payload)) for payload in run.proxy.requests if not payload.get('tools')]
        return sum(rows) / max(1, len(rows))
    assert current.verdict.correct and mean(current) <= 0.7 * mean(control), (mean(control), mean(current))


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('status,body', [(403, L.KEY_LIMIT_BODY), (402, L.INSUFFICIENT_BODY)])
def test_definitive_exhaustion_stop_is_preserved(slot, status, body):
    live_world = L.LiveWorld('t-20fcb00ff0')
    run = L.run_engine(L.load_engine(slot), live_world, lambda payload, proxy: L.ProviderError(status, body))
    assert run.error is None and not run.hung, run.error
    assert len(run.proxy.requests) == 1 and not live_world.calls, [request['model'] for request in run.proxy.requests]
