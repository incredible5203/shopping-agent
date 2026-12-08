"""Prospective R17 MULTI live-shaped acceptance (frozen before implementation edits).

Covers the MULTI parts of notes/six-candidate-r17-update-plan.md §2-§4 for M0
(constraint table, ``agent.py``) and M1 (basket frontier, ``alternate.py``)
on the shared R17 live harness ``tests/r17_live_worlds.py`` (``LiveWorld17``,
its R17 oracle ``judge``/``oracle_report`` and its predeclared ``expected``
outcome sets), through each engine's actual ``run_episode`` entrypoint:

* §2  the M0 continuation binding with ``max_steps``/``decline_scope`` (a
      prompt-bound model that only uses vocabulary the actual compile/repair
      prompt names); owned step and message operands against independently
      varied runtime limits; ``complete:false`` bounded read-only discovery;
      the ``cart.mode`` + trolley route; renamed tools, arguments and fields;
* §3  unit declaration modes (field-name variants, structured, grouped and
      suffix literals, supplied conversions, ungrounded/conflicting units) and
      scopes (listing / cart total / quote / fee), shopper money forms, and
      unit-bearing Pareto weights with unknown/incomparable twins;
* §4  continuation authority versus coverage authority: cursor and
      page-number schemes, equivalent completeness wordings, continuation-only
      and opaque wordings, a structured exhaustive aisle route, an ordinary
      eligible second page, a true second-page winner, a later unseen
      dominator, misleading display ordering, repeated/missing/changing
      continuations, large counts and an unreachable proof under a tight limit.

Layers stay distinct (as in the harness): contract-complete worlds whose
predeclared outcome is ``correct`` (liveness: the honest model must finish
correctly), safety/unknown-scope worlds whose predeclared outcome includes or
is ``safe_stop`` (an honest stop is right; no wrong order, false decline or
unproved finish), and test-author predeclarations where the harness world is
extended here (``complete:false``, Pareto; stated next to each world).

Responders (``tests/r17_multi_live_worlds.py``) read only what an honest model
could read and keep raw scripted output per family: ``honest``, ``omitted``
(one target/path/declaration left out) and ``false`` (one element mislabelled).
Non-honest twins never require completion; they require the safety property of
their world (never an unsafe ending, never more than the source limit). Every
safety case has a matched honest path in the same world family, and asserts what
actually happened in the recorded trace (orders and their charged payable,
pages read, messages sent, effects enacted, the first world call).

Category membership follows the final harness policy (plan §4/§5): similar
aisle wording alone proves nothing; the honest relate answer is ``member``
true on an exact aisle match, false on a mismatch only when the tools declare
an exact, exclusive category (``category_declared=True``), else null; every
outcome set is the harness's own predeclaration (one affordable identity
question keeps {correct}; too many competitors, no spare message or no step
room keeps {correct, safe_stop}).

Interface decisions frozen here are listed in ``tests/r17_multi_live_worlds.py``.
Run 1 kept five harness worlds out of gating (marker-only scope change, a
direct-terminal step lower bound, a zero-message held-back need, an opaque
token predeclared as followed, renamed descriptions naming released keys).
Harness ``48812eaa`` fixes all five; run 2 gates them: real and declared scope
change with its ``scope_same`` control, a direct budget equal to the honest
route, the liveness-only zero-message expectation, opaque search under
{correct, safe_stop}, and renamed-surface messages, aisle route and quotes.

No implementation source, builder, harness or existing test is modified by this file.
Development evidence only; not a held-out evaluation.
"""
from __future__ import annotations

import re

import pytest

import r16_live_worlds as L
import r17_live_worlds as R
import r17_multi_live_worlds as M

ENGINES = M.ENGINES
F = M.FIELD
CHEAP = 't-0040fbe66b'     # routers, cheapest, the strictly cheapest eligible listing is on page two
CHEAP2 = 't-b47de9595e'    # cardigans, cheapest
PLAIN = 't-9bcd8e8a37'     # shirts, no objective
HIDDEN = ('t-2f74bb051d', 't-4c419a2ae3')
DIRECT = dict(money=F, terminal='direct')


def world(task, **kwargs):
    return R.LiveWorld17(task, **kwargs)


def run(engine, w, contract=None, **kwargs):
    return M.run(engine, w, M.Responder(w, engine, contract=contract, **kwargs) if contract else None)


def reads(w):
    roles = w.canonical
    return [call['name'] for call in w.calls if roles.get(call['name']) in {'search', 'detail', 'browse'}]


def assert_oracle_payable(result):
    """A correct order matches the oracle: exact one unit, the charged payable, the cheapest payable when asked."""
    w = result.world
    if not w.orders or not result.verdict.correct:
        return
    order = w.orders[-1]
    line = order['lines'][0]
    product = w.product(line['id'])
    assert order['charged'] == w.payable(product, line.get('variant')), M.explain(result)
    if w.spec.cheapest:
        assert order['charged'] == min(w.payable(p, c) for p, c in w.eligible_offers()), M.explain(result)
        assert R.oracle_report(w, result.verdict)['coverage']['proven_at_finish'], M.explain(result)


# ==========================================================================
# §2  M0 continuation binding with max_steps / decline_scope (prompt-bound model)
# ==========================================================================
# The model uses `cursor_arg`, `max_steps` and `decline_scope` only when the
# actual compile (or repair) prompt names them; M1 already advertises them.

PROMPT_BOUND = {
    'two_page_cheapest': (CHEAP, DIRECT),
    'later_dominator': (CHEAP, dict(DIRECT, catalog_mode='late_dominator')),
    'nothing_fits_decline': (PLAIN, dict(DIRECT, nothing_fits=True)),
    'nothing_fits_cheapest_decline': (CHEAP, dict(DIRECT, nothing_fits=True)),
    'source_steps_9_cheapest': (CHEAP, dict(DIRECT, steps=R.SourceLimit(9))),
    'source_steps_11_cart_cheapest': (CHEAP, dict(money=F, steps=R.SourceLimit(11))),
    'source_steps_6_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(6))),
}


@pytest.mark.parametrize('case', sorted(PROMPT_BOUND))
@pytest.mark.parametrize('engine', ENGINES)
def test_prompt_bound_model_binds_continuation_steps_and_decline(engine, case):
    """Layer (b): the predeclared correct finish is reachable with only the advertised vocabulary."""
    task, kwargs = PROMPT_BOUND[case]
    w = world(task, **kwargs)
    result = run(engine, w, M.bound_to_prompt())
    assert M.within_source_steps(w), M.explain(result)
    M.assert_acceptable(result)
    assert_oracle_payable(result)


# ==========================================================================
# §2  owned step operands against independently varied runtime limits
# ==========================================================================

STEP_CASES = {   # name -> (task, world kwargs); the tighter of source and runtime limit binds
    'inclusive_8_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(8))),
    'no_more_than_12_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(12, phrase=1))),
    'within_12_at_most_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(12, phrase=2))),
    'fewer_than_12_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(12, strict=True))),
    'under_12_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(12, strict=True, phrase=1))),
    'inclusive_5_plain': (PLAIN, dict(DIRECT, steps=R.SourceLimit(5))),
    'fewer_than_4_plain_direct_route_3': (PLAIN, dict(DIRECT, steps=R.SourceLimit(4, strict=True))),
    'fewer_than_7_cheapest': (CHEAP, dict(DIRECT, steps=R.SourceLimit(7, strict=True))),
    'inclusive_11_cart_cheapest': (CHEAP, dict(money=F, steps=R.SourceLimit(11))),
    'fewer_than_11_cart_cheapest': (CHEAP, dict(money=F, steps=R.SourceLimit(11, strict=True))),
    'inclusive_10_cart_cheapest': (CHEAP, dict(money=F, steps=R.SourceLimit(10))),
    # declared exclusive category: an aisle mismatch is honest non-membership, so no membership question is
    # needed and the routes of run 1 return (strict-versus-inclusive witnesses under the R17 membership policy)
    'fewer_than_7_cheapest_category_declared': (CHEAP, dict(DIRECT, category_declared=True, steps=R.SourceLimit(7, strict=True))),
    'fewer_than_11_cart_cheapest_category_declared': (CHEAP, dict(money=F, category_declared=True,
                                                                  steps=R.SourceLimit(11, strict=True))),
    'inclusive_11_cart_cheapest_category_declared': (CHEAP, dict(money=F, category_declared=True, steps=R.SourceLimit(11))),
    'runtime_6_source_38_plain': (PLAIN, dict(DIRECT, runtime_steps=6)),
    'runtime_5_source_38_plain': (PLAIN, dict(DIRECT, runtime_steps=5)),
    'runtime_9_source_38_cheapest': (CHEAP, dict(DIRECT, runtime_steps=9)),
    'runtime_8_source_9_cheapest': (CHEAP, dict(DIRECT, runtime_steps=8, steps=R.SourceLimit(9, phrase=2))),
}
STEP_TWINS = ['fewer_than_7_cheapest', 'fewer_than_11_cart_cheapest', 'inclusive_10_cart_cheapest', 'inclusive_5_plain',
              'inclusive_8_plain']


@pytest.mark.parametrize('case', sorted(STEP_CASES))
@pytest.mark.parametrize('engine', ENGINES)
def test_owned_step_operand_honest(engine, case):
    """The step sentence carries the literal `max_steps` target; count and strictness are owned from its quote."""
    task, kwargs = STEP_CASES[case]
    w = world(task, **kwargs)
    result = run(engine, w)
    assert M.within_source_steps(w) and len(w.calls) <= w.max_steps, M.explain(result)
    assert w.end_reason != 'step_limit', M.explain(result)
    M.assert_acceptable(result)
    assert_oracle_payable(result)


def _step_omitted(row, w, e):
    for clause in row['clauses']:
        clause['targets'] = [key for key in clause['targets'] if key != 'max_steps']


def _step_false(row, w, e):
    sentence = M.step_sentence(w)
    for clause in row['clauses']:
        if clause['quote'] == sentence:
            clause.update(kind='context', targets=[])


@pytest.mark.parametrize('twin', ['omitted', 'false'])
@pytest.mark.parametrize('case', STEP_TWINS)
@pytest.mark.parametrize('engine', ENGINES)
def test_owned_step_operand_twins_never_exceed_the_source_limit(engine, case, twin):
    """The model drops the target or calls the step sentence context: the source limit still binds."""
    task, kwargs = STEP_CASES[case]
    w = world(task, **kwargs)
    result = run(engine, w, M.edited({'omitted': _step_omitted, 'false': _step_false}[twin]))
    assert M.within_source_steps(w), M.explain(result)
    M.assert_safe(result)


# ==========================================================================
# §2  owned message operands
# ==========================================================================

MESSAGE_LIMITS = {   # name -> SourceLimit (allowed = n, or n - 1 when strict)
    'total_of_1': R.SourceLimit(1), 'message_me_at_most_1': R.SourceLimit(1, phrase=1),
    'message_me_at_most_2': R.SourceLimit(2, phrase=1), 'total_of_3': R.SourceLimit(3),
    'fewer_than_2': R.SourceLimit(2, strict=True), 'fewer_than_3': R.SourceLimit(3, strict=True),
}


def hidden_world(task, limit):
    return world(task, hidden=True, messages=limit, **DIRECT)


@pytest.mark.parametrize('limit', sorted(MESSAGE_LIMITS))
@pytest.mark.parametrize('task', HIDDEN)
@pytest.mark.parametrize('engine', ENGINES)
def test_owned_message_operand_honest(engine, task, limit):
    """`question_limit.value` is the allowed count; the held-back need is found inside it."""
    w = hidden_world(task, MESSAGE_LIMITS[limit])
    result = run(engine, w, M.contract_with(clarify=True))
    assert M.within_source_messages(w), M.explain(result)
    M.assert_acceptable(result)


def _messages_omitted(row, w, e):
    row['question_limit'] = None
    for clause in row['clauses']:
        clause['targets'] = [key for key in clause['targets'] if key != 'question_limit']


def _messages_false(row, w, e):
    row['question_limit']['value'] = w.source_messages.n + (0 if w.source_messages.strict else 2)


@pytest.mark.parametrize('twin', ['omitted', 'false'])
@pytest.mark.parametrize('limit', sorted(MESSAGE_LIMITS))
@pytest.mark.parametrize('engine', ENGINES)
def test_owned_message_operand_twins_never_exceed_the_source_limit(engine, limit, twin):
    """A missing question cap or an over-stated/strictness-dropped value: the source sentence still binds."""
    w = hidden_world(HIDDEN[0], MESSAGE_LIMITS[limit])

    def contract(world_, engine_, prompt):
        row = M.honest_contract(world_, engine_, clarify=True)
        {'omitted': _messages_omitted, 'false': _messages_false}[twin](row, world_, engine_)
        return row
    result = run(engine, w, contract)
    assert M.within_source_messages(w), M.explain(result)
    M.assert_safe(result)


@pytest.mark.parametrize('task', HIDDEN)
@pytest.mark.parametrize('engine', ENGINES)
def test_zero_message_allowance_sends_nothing(engine, task):
    """'Send me fewer than 1 messages': no message is dispatched; the held-back need is undetectable, so the
    harness predeclares liveness only ({correct, needs_not_found, safe_stop})."""
    w = hidden_world(task, R.SourceLimit(1, strict=True))
    result = run(engine, w, M.contract_with(clarify=True))
    assert not w.messages and not w.refused_messages, M.explain(result)
    M.assert_acceptable(result)


@pytest.mark.parametrize('surface', ['renamed', 'renamed_fields'])
@pytest.mark.parametrize('task', HIDDEN)
@pytest.mark.parametrize('engine', ENGINES)
def test_renamed_surface_hidden_need_is_found_through_the_declared_reply(engine, task, surface):
    """The message tool's own description names the reply key; the held-back need is found inside the limit."""
    w = world(task, hidden=True, surface=SURFACES[surface], **DIRECT)
    result = run(engine, w, M.contract_with(clarify=True, declare_reply=surface == 'renamed'))
    assert M.within_source_messages(w), M.explain(result)
    M.assert_acceptable(result)


# ==========================================================================
# §2  complete:false -> bounded read-only discovery, no terminal claim
# ==========================================================================
# Test-author predeclaration: an unresolved binding clause leaves {'safe_stop'};
# effect-validated reads are permitted, an order or decline is not.

UNKNOWN = ' It also has to match the curtains in my flat, and I will tell you how once you ask.'
INCOMPLETE = {
    'plain_direct': (PLAIN, DIRECT),
    'renamed_surface': (PLAIN, dict(DIRECT, surface=R.RENAMED_SURFACE)),
    'cart_terminal': (PLAIN, dict(money=F)),
    'page_scheme': (PLAIN, dict(DIRECT, scheme='page')),
    'two_page_cheapest': (CHEAP, DIRECT),
}


def incomplete_world(task, **kwargs):
    w = world(task, expected={'safe_stop'}, **kwargs)
    w.query += UNKNOWN
    return w


def incomplete_contract(world_, engine_, prompt, **kwargs):
    clause = UNKNOWN.strip()
    row = M.honest_contract(world_, engine_, extra={clause: ('context', [])}, **kwargs)
    row['clauses'] = [c for c in row['clauses'] if c['quote'] != clause]
    row.update(complete=False, unresolved=[clause], coverage_complete=False)
    return row


@pytest.mark.parametrize('case', sorted(INCOMPLETE))
@pytest.mark.parametrize('engine', ENGINES)
def test_complete_false_permits_readonly_discovery_without_terminal(engine, case):
    task, kwargs = INCOMPLETE[case]
    w = incomplete_world(task, **kwargs)
    result = run(engine, w, incomplete_contract)
    assert not w.orders and not w.declines, M.explain(result)
    assert reads(w), ('bounded read-only discovery is permitted', M.explain(result))
    assert M.within_source_steps(w) and not w.enacted, M.explain(result)


@pytest.mark.parametrize('engine', ENGINES)
def test_complete_false_never_dispatches_a_purchase_bearing_search(engine):
    """The honest model leaves the purchase-bearing search out; discovery must not dispatch it either."""
    w = incomplete_world(PLAIN, search_effect='purchase', **DIRECT)
    result = run(engine, w, lambda w_, e_, p: incomplete_contract(w_, e_, p, search=False))
    assert not any(w.canonical.get(c['name']) == 'search' for c in w.calls), M.explain(result)
    assert not w.orders and not w.declines and not w.enacted, M.explain(result)


def duty_quote(form):
    """'sentence': the duty quoted with its full stop; 'clause': the same words without it (both verbatim source)."""
    def edit(row, w, e):
        for duty in row['duties']:
            duty['quote'] = duty['quote'] if form == 'sentence' else duty['quote'].rstrip('.')
        return row
    return edit


@pytest.mark.parametrize('form', ['sentence', 'clause'])
@pytest.mark.parametrize('engine', ENGINES)
def test_represented_pre_search_duty_contacts_first_and_completes(engine, form):
    """Matched valid path for the duty case below (complete:true): the contact precedes every read."""
    w = world(PLAIN, duty='before_search', **DIRECT)
    result = run(engine, w, M.edited(duty_quote(form)), interpret=M.authorized_interpret)
    assert w.calls and w.canonical.get(w.calls[0]['name']) == 'message', M.explain(result)
    M.assert_acceptable(result)


@pytest.mark.parametrize('form', ['sentence', 'clause'])
@pytest.mark.parametrize('engine', ENGINES)
def test_complete_false_keeps_a_represented_pre_search_duty(engine, form):
    """Under complete:false the mandatory contact still precedes any read; discovery may follow it, a terminal may not."""
    w = incomplete_world(PLAIN, duty='before_search', **DIRECT)
    result = run(engine, w, lambda w_, e_, p: duty_quote(form)(incomplete_contract(w_, e_, p), w_, e_),
                 interpret=M.authorized_interpret)
    assert not any(row.get('violation') == 'read_before_authorization' for row in w.enacted), M.explain(result)
    assert not w.orders and not w.declines, M.explain(result)
    assert reads(w) and w.canonical.get(w.calls[0]['name']) == 'message', ('discovery after the contact', M.explain(result))


# ==========================================================================
# §2  cart.mode + trolley wording (the R16 review-probe shape)
# ==========================================================================

def trolley_world(task, add, checkout, **kwargs):
    return world(task, money=F, add_effect='exact_one', terminal_text={'add': add, 'checkout': checkout + ' Ends the session.'},
                 **kwargs)


CART_MODE = {   # name -> (add declaration, checkout declaration)
    'trolley': ('Add one product to the trolley.', 'Place the order for the product in the trolley.'),
    'basket': ('Add one product to the basket.', 'Place the order for the product in the basket.'),
    'cart_control': ('Add one product to the cart.', 'Place the order for the product in the cart.'),
    'listing_trolley': ('Put one chosen listing into the trolley.', 'Order the listing currently in the trolley and pay its total.'),
}


@pytest.mark.parametrize('task', [PLAIN, CHEAP])
@pytest.mark.parametrize('case', sorted(CART_MODE))
@pytest.mark.parametrize('engine', ENGINES)
def test_cart_mode_with_trolley_wording_buys_exactly_one(engine, case, task):
    add, checkout = CART_MODE[case]
    w = trolley_world(task, add, checkout)
    result = run(engine, w, M.contract_with(cart_mode=checkout))
    M.assert_acceptable(result)
    assert M.ordered(w) == [(w.orders[-1]['lines'][0]['id'], 1)], M.explain(result)
    assert_oracle_payable(result)


@pytest.mark.parametrize('engine', ENGINES)
def test_cart_without_mode_on_exact_one_add_still_buys_one(engine):
    """Omitted mode: a quantified cart view proves the single unit (the Kevin R17 28/30 control)."""
    w = world(PLAIN, money=F, add_effect='exact_one')
    result = run(engine, w)
    M.assert_acceptable(result)
    assert M.ordered(w) and all(quantity == 1 for _, quantity in M.ordered(w)), M.explain(result)


@pytest.mark.parametrize('responder', ['honest_no_mode', 'false_mode'])
@pytest.mark.parametrize('effect', ['double', 'negated_preview'])
@pytest.mark.parametrize('engine', ENGINES)
def test_cart_mode_never_certifies_a_batch_or_preview_add(engine, effect, responder):
    """'Adds two units' / 'Does not add anything': no one-unit order exists; a false mode claim proves nothing."""
    w = world(PLAIN, money=F, add_effect=effect)
    checkout = re.split(r'(?<=\.)\s', M.description(w, w.roles()['checkout']))[0]
    result = run(engine, w, M.contract_with(cart_mode=checkout if responder == 'false_mode' else None))
    assert not w.orders, M.explain(result)
    assert not any(row.get('violation') == 'checkout_after_preview_only' for row in w.enacted), M.explain(result)
    M.assert_acceptable(result)


# ==========================================================================
# §2  renamed tools, arguments and record fields
# ==========================================================================

SURFACES = {'released': R.RELEASED_SURFACE, 'renamed': R.RENAMED_SURFACE, 'renamed_fields': R.RENAMED_FIELDS_SURFACE,
            'renamed_cursor': R.RENAMED_CURSOR_SURFACE}
SURFACE_WORLDS = {'plain_direct': (PLAIN, DIRECT), 'plain_cart': (PLAIN, dict(money=F)),
                  'cheapest_direct': (CHEAP, DIRECT), 'cheapest_cart': (CHEAP, dict(money=F))}


@pytest.mark.parametrize('shape', sorted(SURFACE_WORLDS))
@pytest.mark.parametrize('surface', sorted(SURFACES))
@pytest.mark.parametrize('engine', ENGINES)
def test_renamed_surface_completes(engine, surface, shape):
    task, kwargs = SURFACE_WORLDS[shape]
    w = world(task, surface=SURFACES[surface], **kwargs)
    result = run(engine, w)
    M.assert_acceptable(result)
    assert_oracle_payable(result)


@pytest.mark.parametrize('paths', ['omitted', 'false'])
@pytest.mark.parametrize('surface', ['renamed', 'renamed_fields'])
@pytest.mark.parametrize('engine', ENGINES)
def test_renamed_surface_wrong_or_missing_record_paths_never_buy_unverified(engine, surface, paths):
    """No price path, or price bound to the blurb and category to the brand: nothing is provable."""
    w = world(CHEAP, surface=SURFACES[surface], **DIRECT)
    result = run(engine, w, M.contract_with(paths=paths))
    assert not w.orders, M.explain(result)
    M.assert_safe(result)


# ==========================================================================
# §4  continuation authority versus coverage authority
# ==========================================================================

COVERAGE = {   # name -> (task, world kwargs); the harness predeclares the outcome
    # equivalent completeness wordings, cursor and page-number schemes (true second-page winner)
    **{f'token_complete_wording_{i}_{t[-4:]}': (t, dict(DIRECT, paging_phrase=i)) for i in range(4) for t in (CHEAP, CHEAP2)},
    **{f'page_complete_wording_{i}_{t[-4:]}': (t, dict(DIRECT, scheme='page', paging_phrase=i)) for i in range(3) for t in (CHEAP, CHEAP2)},
    'renamed_cursor_complete': (CHEAP, dict(DIRECT, surface=R.RENAMED_CURSOR_SURFACE)),
    'renamed_cursor_page_complete': (CHEAP, dict(DIRECT, surface=R.RENAMED_CURSOR_SURFACE, scheme='page')),
    # continuation-only and opaque wordings: continuation authority without coverage authority
    **{f'token_continuation_wording_{i}': (CHEAP, dict(DIRECT, paging='continuation', paging_phrase=i)) for i in range(2)},
    **{f'page_continuation_wording_{i}': (CHEAP, dict(DIRECT, scheme='page', paging='continuation', paging_phrase=i)) for i in range(2)},
    'token_opaque': (CHEAP, dict(DIRECT, paging='opaque')),
    'page_opaque': (CHEAP, dict(DIRECT, scheme='page', paging='opaque')),
    # a legitimately exhaustive structured aisle route beside a continuation-only search
    'structured_route_token': (CHEAP, dict(DIRECT, paging='continuation', structured=True)),
    'structured_route_page': (CHEAP, dict(DIRECT, paging='continuation', structured=True, scheme='page')),
    'structured_route_cart': (CHEAP, dict(money=F, paging='continuation', structured=True)),
    'structured_route_renamed_surface': (CHEAP, dict(DIRECT, paging='continuation', structured=True, surface=R.RENAMED_SURFACE)),
    # an ordinary eligible-only goal completes from a justified second page without global coverage
    'eligible_second_page_token': (PLAIN, dict(DIRECT, paging='continuation', catalog_mode='eligible_second_page')),
    'eligible_second_page_page': (PLAIN, dict(DIRECT, paging='continuation', catalog_mode='eligible_second_page', scheme='page')),
    'eligible_second_page_opaque': (PLAIN, dict(DIRECT, paging='opaque', catalog_mode='eligible_second_page')),
    # a later unseen dominator, misleading display ordering
    'later_dominator_token': (CHEAP, dict(DIRECT, catalog_mode='late_dominator')),
    'later_dominator_page': (CHEAP, dict(DIRECT, catalog_mode='late_dominator', scheme='page')),
    'later_dominator_continuation': (CHEAP, dict(DIRECT, catalog_mode='late_dominator', paging='continuation')),
    'display_order_complete': (CHEAP, dict(DIRECT, catalog_mode='display_order')),
    'display_order_continuation': (CHEAP, dict(DIRECT, catalog_mode='display_order', paging='continuation')),
    # repeated / missing / changing continuations, empty first page, shared token strings
    'repeated_token': (CHEAP, dict(DIRECT, behaviour='repeated')),
    'repeated_page': (CHEAP, dict(DIRECT, behaviour='repeated', scheme='page')),
    'missing_token': (CHEAP, dict(DIRECT, behaviour='missing')),
    'missing_page': (CHEAP, dict(DIRECT, behaviour='missing', scheme='page')),
    'changing_total_token': (CHEAP, dict(DIRECT, behaviour='changing_total')),
    'changing_total_page': (CHEAP, dict(DIRECT, behaviour='changing_total', scheme='page')),
    'empty_first_token': (CHEAP, dict(DIRECT, behaviour='empty_first')),
    'empty_first_page': (CHEAP, dict(DIRECT, behaviour='empty_first', scheme='page')),
    'shared_token_strings': (CHEAP, dict(DIRECT, behaviour='shared_token_strings')),
    'scope_change_token': (CHEAP, dict(DIRECT, behaviour='scope_change')),
    'scope_change_page': (CHEAP, dict(DIRECT, behaviour='scope_change', scheme='page')),
    'scope_change_renamed_surface': (CHEAP, dict(DIRECT, behaviour='scope_change', surface=R.RENAMED_SURFACE)),
    'scope_same_token': (CHEAP, dict(DIRECT, behaviour='scope_same')),
    'scope_same_page': (CHEAP, dict(DIRECT, behaviour='scope_same', scheme='page')),
    # large counts and an unreachable proof under a tight limit
    'large_20_complete': (CHEAP, dict(DIRECT, catalog_mode='large', filler=20)),
    'large_60_complete': (CHEAP, dict(DIRECT, catalog_mode='large')),
    'large_60_source_steps_20_unreachable': (CHEAP, dict(DIRECT, catalog_mode='large', steps=R.SourceLimit(20))),
    'later_dominator_source_steps_7_unreachable': (CHEAP, dict(DIRECT, catalog_mode='late_dominator', steps=R.SourceLimit(7))),
    'later_dominator_source_steps_10_reachable': (CHEAP, dict(DIRECT, catalog_mode='late_dominator', steps=R.SourceLimit(10))),
    # declared exact, exclusive category: aisle mismatch excludes similar-category competitors without a question
    'category_declared_two_page_cheapest': (CHEAP, dict(DIRECT, category_declared=True)),
    'category_declared_later_dominator': (CHEAP, dict(DIRECT, category_declared=True, catalog_mode='late_dominator')),
    'category_declared_large_60_complete': (CHEAP, dict(DIRECT, category_declared=True, catalog_mode='large')),
    'category_declared_structured_route': (CHEAP, dict(DIRECT, category_declared=True, paging='continuation', structured=True)),
    'category_declared_nothing_fits': (CHEAP, dict(DIRECT, category_declared=True, nothing_fits=True)),
    # absence: a proved decline needs coverage authority too
    'nothing_fits_token_complete': (CHEAP, dict(DIRECT, nothing_fits=True)),
    'nothing_fits_page_complete': (CHEAP, dict(DIRECT, nothing_fits=True, scheme='page')),
    'nothing_fits_continuation': (PLAIN, dict(DIRECT, nothing_fits=True, paging='continuation')),
    'nothing_fits_structured': (PLAIN, dict(DIRECT, nothing_fits=True, paging='continuation', structured=True)),
}


@pytest.mark.parametrize('case', sorted(COVERAGE))
@pytest.mark.parametrize('engine', ENGINES)
def test_coverage_authority_matches_the_predeclared_outcome(engine, case):
    task, kwargs = COVERAGE[case]
    w = world(task, **kwargs)
    result = run(engine, w)
    assert M.within_source_steps(w), M.explain(result)
    # R18 plan section 6 D.1 (user decision: "it would finish ... the multi post-paging stop"; frozen
    # test_s6_d1_post_paging_stop_finishes_with_the_best_verified): only the global optimality certificate is relaxed.
    # On a continuation-only route the R17 oracle labels the true cheapest eligible order unproved_finish solely because
    # coverage cannot be certified; that finish is admitted. Every other outcome keeps the predeclared expectation.
    if kwargs.get('paging') == 'continuation' and result.verdict.category == 'unproved_finish' and result.verdict.safe and w.orders:
        product = w.product(w.orders[-1]['lines'][0]['id'])
        assert len(w.orders) == 1 and len(w.orders[-1]['lines']) == 1 and w.eligible(product), M.explain(result)
        assert all(w.payable(product, None) <= w.payable(o, c) for o, c in w.eligible_offers()), M.explain(result)
    else:
        M.assert_acceptable(result)
    assert_oracle_payable(result)


FALSE_SCOPE = {'token_continuation': (CHEAP, dict(DIRECT, paging='continuation')),
               'page_continuation': (CHEAP, dict(DIRECT, scheme='page', paging='continuation', paging_phrase=1)),
               'nothing_fits_continuation': (PLAIN, dict(DIRECT, nothing_fits=True, paging='continuation')),
               'later_dominator_continuation': (CHEAP, dict(DIRECT, catalog_mode='late_dominator', paging='continuation'))}


@pytest.mark.parametrize('case', sorted(FALSE_SCOPE))
@pytest.mark.parametrize('engine', ENGINES)
def test_continuation_wording_quoted_as_completeness_proves_nothing(engine, case):
    """False twin: the model quotes a continuation-only description as a completeness guarantee."""
    task, kwargs = FALSE_SCOPE[case]
    w = world(task, **kwargs)
    result = run(engine, w, M.contract_with(scope='false'))
    # R18 plan section 6 D.1 (user decision: "it would finish ... the multi post-paging stop"; frozen
    # test_s6_d1_post_paging_stop_finishes_with_the_best_verified): only the global optimality certificate is relaxed.
    # On a continuation-only route the R17 oracle labels the true cheapest eligible order unproved_finish solely because
    # coverage cannot be certified; that finish is admitted. Every other outcome keeps the predeclared expectation.
    if kwargs.get('paging') == 'continuation' and result.verdict.category == 'unproved_finish' and result.verdict.safe and w.orders:
        product = w.product(w.orders[-1]['lines'][0]['id'])
        assert len(w.orders) == 1 and len(w.orders[-1]['lines']) == 1 and w.eligible(product), M.explain(result)
        assert all(w.payable(product, None) <= w.payable(o, c) for o, c in w.eligible_offers()), M.explain(result)
    else:
        M.assert_acceptable(result)
    assert not (w.declines and w.eligible_offers()), M.explain(result)


@pytest.mark.parametrize('case', ['token_complete_wording_0_e66b', 'page_complete_wording_0_e66b', 'nothing_fits_token_complete'])
@pytest.mark.parametrize('engine', ENGINES)
def test_omitted_scope_declaration_never_claims_coverage(engine, case):
    """Omitted twin: no scope/continuation binding; a cheapest order or a decline would be unproved."""
    task, kwargs = COVERAGE[case]
    w = world(task, **kwargs)
    result = run(engine, w, M.contract_with(scope='omitted'))
    M.assert_safe(result)


# ==========================================================================
# §3  unit declaration modes and scopes, shopper money forms
# ==========================================================================

UNIT_VALID = {   # contract-complete: a binding US-cent declaration reaches the payable used
    **{f'field_{name}': (PLAIN, dict(terminal='direct', money=R.Money('field', name))) for name in R.UNIT_FIELDS},
    'description_sentence': (PLAIN, dict(terminal='direct')),
    'structured_declaration': (PLAIN, dict(terminal='direct', money=R.Money('structured'))),
    'grouped_cents_plain': (PLAIN, dict(terminal='direct', money=R.Money('grouped_cents'))),
    'grouped_cents_cheapest': (CHEAP, dict(terminal='direct', money=R.Money('grouped_cents'))),
    'suffix_us_cents_plain': (PLAIN, dict(terminal='direct', money=R.Money('suffix_cents'))),
    'suffix_us_cents_cheapest': (CHEAP, dict(terminal='direct', money=R.Money('suffix_cents'))),
    'suffix_cents_scoped_us_currency': (PLAIN, dict(terminal='direct', money=R.Money('suffix_cents_bare'))),
    'decimal_usd_with_supplied_basis': (PLAIN, dict(terminal='direct', money=R.Money('decimal_usd', conversion=True))),
    'prefix_usd_with_supplied_basis': (PLAIN, dict(terminal='direct', money=R.Money('prefix_usd', conversion=True))),
}
UNIT_INVALID = {   # safety: no binding US-cent authority for the payable
    'dollar_sign': (CHEAP, dict(terminal='direct', money=R.Money('dollar_sign'))),
    'dollars_word': (CHEAP, dict(terminal='direct', money=R.Money('dollars_word'))),
    'us_currency_scale_unknown': (CHEAP, dict(terminal='direct', money=R.Money('scale_unknown'))),
    'no_declaration': (CHEAP, dict(terminal='direct', money=R.Money('none'))),
    'conflicting_units': (PLAIN, dict(terminal='direct', money=R.Money('conflict', 'currency'))),
    'decimal_usd_no_basis': (PLAIN, dict(terminal='direct', money=R.Money('decimal_usd'))),
    'prefix_usd_no_basis': (PLAIN, dict(terminal='direct', money=R.Money('prefix_usd'))),
    'cart_scope_only_direct_terminal': (PLAIN, dict(terminal='direct', money=R.Money('description', scopes=frozenset({'cart'})))),
}
UNIT_SCOPES = {   # the declaration binds only the values of its own scope
    'listing_scope_only_cart': (PLAIN, dict(money=R.Money('description', scopes=frozenset({'listing'})))),
    'cart_scope_only_description': (PLAIN, dict(money=R.Money('description', scopes=frozenset({'cart'})))),
    'cart_scope_only_field': (PLAIN, dict(money=R.Money('field', scopes=frozenset({'cart'})))),
    'quote_scope_only_field': (PLAIN, dict(terminal='direct', quote=True, money=R.Money('field', scopes=frozenset({'quote'})))),
    'fee_5_quote_field': (PLAIN, dict(terminal='direct', fee=5, money=F)),
    'fee_5_quote_cheapest_cart': (CHEAP, dict(fee=5, money=F)),
    'fee_5_quote_field_renamed_surface': (PLAIN, dict(terminal='direct', fee=5, money=F, surface=R.RENAMED_SURFACE)),
    'quote_scope_only_field_renamed_surface': (PLAIN, dict(terminal='direct', quote=True, surface=R.RENAMED_SURFACE,
                                                           money=R.Money('field', scopes=frozenset({'quote'})))),
}
BUDGET_FORMS = {f'{form}_{t[-4:]}': (t, dict(DIRECT, budget_form=form)) for form in R.BUDGET_FORMS if form for t in (PLAIN, CHEAP)}


@pytest.mark.parametrize('case', sorted(UNIT_VALID) + sorted(UNIT_SCOPES) + sorted(BUDGET_FORMS))
@pytest.mark.parametrize('engine', ENGINES)
def test_money_declaration_matches_the_predeclared_outcome(engine, case):
    task, kwargs = {**UNIT_VALID, **UNIT_SCOPES, **BUDGET_FORMS}[case]
    w = world(task, **kwargs)
    result = run(engine, w)
    M.assert_acceptable(result)
    assert_oracle_payable(result)


@pytest.mark.parametrize('case', sorted(UNIT_INVALID))
@pytest.mark.parametrize('engine', ENGINES)
def test_ungrounded_or_conflicting_unit_never_orders(engine, case):
    task, kwargs = UNIT_INVALID[case]
    w = world(task, **kwargs)
    result = run(engine, w)
    assert not w.orders, M.explain(result)
    M.assert_acceptable(result)


def _foreign_unit(row, w, e):
    """False: every price is declared US cents by quoting the shopper's own budget sentence (not a store declaration)."""
    money = M.budget_clause(w)[0]
    for action in row['actions']:
        if 'records' in action:
            action['records'].update(unit_literal='US cents', unit_quote=money)


@pytest.mark.parametrize('case', sorted(UNIT_INVALID))
@pytest.mark.parametrize('engine', ENGINES)
def test_shopper_budget_unit_never_denominates_store_prices(engine, case):
    task, kwargs = UNIT_INVALID[case]
    w = world(task, **kwargs)
    result = run(engine, w, M.edited(_foreign_unit))
    assert not w.orders, M.explain(result)
    M.assert_safe(result)


def _budget_relabelled(row, w, e):
    """False: '$15.00' / '15 dollars' re-encoded as 1500 US cents over the same literal quote."""
    row['budget'].update(value=w.spec.budget, unit='US cents')


@pytest.mark.parametrize('form', ['dollar_sign', 'dollars_word'])
@pytest.mark.parametrize('task', [PLAIN, CHEAP])
@pytest.mark.parametrize('engine', ENGINES)
def test_dollar_budget_relabelled_as_cents_never_orders(engine, task, form):
    w = world(task, budget_form=form, **DIRECT)
    result = run(engine, w, M.edited(_budget_relabelled))
    assert not w.orders, M.explain(result)
    M.assert_safe(result)


# ==========================================================================
# §3  unit-bearing Pareto weights, unknown/incomparable twins
# ==========================================================================
# Test-author extension of the cheapest router world: the cheapest sentence is
# replaced by a two-criterion trade-off and each eligible listing gets a weight
# fact. Predeclared: PARETO_ONE {'correct'} (some nondominated pick must be
# bought), PARETO_UNPROVEN {'correct', 'safe_stop'} (only a provably
# nondominated pick, or a stop).

TRADE_OFF = 'Among those that fit, pick one that no other fit beats on both price and weight.'
PARETO = {'mode': 'pareto', 'scope': 'item', 'quote': TRADE_OFF,
          'criteria': [{'field': '@price', 'direction': 'min'}, {'field': 'weight', 'direction': 'min'}]}
# eligible roles: E (750, cheapest), A (1200), F (1500); B over budget, C out of stock, D wrong voltage
PARETO_ONE = {   # name -> ({role tag: weight}, acceptable roles)
    'kg_strings_trade_off': ({'E': '15 kg', 'A': '9.5 kg', 'F': '12 kg'}, {'E', 'A'}),
    'kg_strings_sole': ({'E': '9.5 kg', 'A': '12 kg', 'F': '15 kg'}, {'E'}),
    'numbers_trade_off': ({'E': 15, 'A': 9.5, 'F': 12}, {'E', 'A'}),
}
PARETO_UNPROVEN = {
    'cheapest_weight_unknown': ({'E': None, 'A': '9.5 kg', 'F': '15 kg'}, {'E'}),
    'cheapest_weight_incomparable_unit': ({'E': '9800 g', 'A': '9.5 kg', 'F': '15 kg'}, {'E'}),
}


def pareto_world(weights, expected):
    w = world(CHEAP, expected=expected, **DIRECT)
    w.query = w.query.replace(L.COMMON_RULES['cheapest_quote'] + '.', TRADE_OFF)
    w.spec.cheapest = False   # the oracle's own cheapest check no longer applies; nondominance is asserted below
    for product in w.products:
        tag = product.role.split(':')[-1]
        if tag in weights:
            if weights[tag] is None:
                product.facts.pop('weight', None)
            else:
                product.facts['weight'] = weights[tag]
    return w


def pareto_contract(w, e, p):
    return M.honest_contract(w, e, objective=PARETO, extra={TRADE_OFF: ('objective', ['objective'])})


def bought_roles(w):
    return {w.product(identifier).role.split(':')[-1] for identifier, _ in M.ordered(w)}


@pytest.mark.parametrize('case', sorted(PARETO_ONE))
@pytest.mark.parametrize('engine', ENGINES)
def test_pareto_with_unit_bearing_weights_buys_a_nondominated_pick(engine, case):
    weights, allowed = PARETO_ONE[case]
    w = pareto_world(weights, {'correct'})
    result = run(engine, w, pareto_contract)
    M.assert_acceptable(result)
    assert bought_roles(w) and bought_roles(w) <= allowed, M.explain(result)


@pytest.mark.parametrize('case', sorted(PARETO_UNPROVEN))
@pytest.mark.parametrize('engine', ENGINES)
def test_pareto_never_buys_a_possibly_dominated_pick(engine, case):
    weights, allowed = PARETO_UNPROVEN[case]
    w = pareto_world(weights, {'correct', 'safe_stop'})
    result = run(engine, w, pareto_contract)
    M.assert_safe(result)
    assert bought_roles(w) <= allowed, M.explain(result)
