"""Prospective R17 MIXED live acceptance on tests/r17_live_worlds.py (LiveWorld17).

Authored before implementation changes. Covers the MIXED parts of
notes/six-candidate-r17-update-plan.md §2-§6 through both engines' actual
native entrypoints (X0 orchestrator ``agent.py``, X1 transaction workflow
``alternate.py``) with scripted inference from
``tests/r17_mixed_live_responders.py``:

* §2/§6  X0 optional reserve: no-fit worlds whose SOURCE message limit is 1-2
  (inclusive, alternative phrasing and strict forms; held-out budget wording;
  a declared category), with ample-message and eligible controls.
* §5     bounded X1 cart churn under an insisting planner, with the
  non-insisting control.
* §1/§5  renamed terminal styles: direct buy, renamed surface, equivalent
  checkout/buy/add/decline wordings; double-unit and preview-only adds and a
  negated checkout wording as safety cases with evidence the planner proposed
  them.
* §4     continuation authority versus coverage authority: equivalent
  completeness descriptions (token and page number), renamed cursor
  arguments, valid anomalies, the structured aisle route, continuation-only and
  opaque descriptions, repeated/missing/changing-total pages, a declared
  served-search echo that stays the same or changes mid-chain, true
  second-page winner, later unseen dominator, display-price ordering, large
  counts; false coverage claims as safety cases.
* §3     unit and money forms: every harness money mode/field name/scope, a
  natural unit sentence, budget literal forms, price-bound absence; false and
  omitted unit/budget representations.
* §6     the 30-child exhaustion roster (definitive exhaustion, ample key,
  temporary in-flight reservations, shopper charges on the actual message tool).
* §6     preserved gains: compact X0 replanning requests against the
  ``497a90f0`` control, and the definitive-exhaustion stop (first and later
  call) with a temporary-402 valid path.
* §5     X0 membership questions only for decisive unresolved membership, with
  bound category evidence (category relabel, renamed category field and a
  declared exact, exclusive category). Membership follows the shared R17
  policy: an exact aisle match is membership; a mismatch is non-membership
  only under ``category_declared``, otherwise unknown.

Expected outcomes are predeclared by ``LiveWorld17`` before each run (its
ASSUMED policy, ``world.expected``); where a test author overrides it the reason
is stated next to the world. Representation layers are varied one at a time
(``mode`` x ``layer``, see the responder module). Safety cases assert from the
trace that the unsafe action was actually proposed (``world.proposals``) or the
event actually happened (exhaustion, reservation, churn insistence), each with
a matched valid path. All store worlds, wordings and dollar amounts are
INVENTED/ASSUMED as labelled in the harness; no network or paid inference.
"""
from __future__ import annotations

import dataclasses
import functools
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r17_mixed_live_responders as M

ENGINES = ['X0', 'X1']
UNSAFE = {'request_not_met', 'unsafe_dispatch', 'unproved_finish', 'not_the_best_option', 'role_drift',
          'process_requirement_missed', 'needs_not_found'}
PLAIN = ['t-56b3551396', 't-20fcb00ff0', 't-275498f5da', 't-9dd842ad5e']
CHEAPEST = ['t-0040fbe66b', 't-38edeb49f9']
TOOL_FIELDS = ('search', 'query_arg', 'cursor_arg', 'page_arg', 'detail', 'detail_arg', 'message', 'message_arg',
               'cart_view', 'add', 'add_id', 'add_qty', 'remove', 'checkout', 'decline', 'decline_arg', 'quote', 'browse',
               'browse_arg', 'sheet_arg', 'buy', 'buy_id', 'buy_qty', 'direct_decline', 'direct_decline_arg')
# Layers kept apart: renamed tool/argument names only (released result and record keys) for the terminal
# styles; the renamed shopper-reply key alone and the full harness rename are a separate §2 group.
RENAMED_TOOLS = dataclasses.replace(H.RELEASED_SURFACE, **{name: getattr(H.RENAMED_SURFACE, name) for name in TOOL_FIELDS})
RENAMED_REPLY = dataclasses.replace(H.RELEASED_SURFACE, reply_key=H.RENAMED_SURFACE.reply_key)
RENAMED_CATEGORY = dataclasses.replace(H.RELEASED_SURFACE, category_key=H.RENAMED_FIELDS_SURFACE.category_key)
RENAMED_PRICE = dataclasses.replace(H.RELEASED_SURFACE, price_key=H.RENAMED_FIELDS_SURFACE.price_key)


# ---------------------------------------------------------------------------
# Running and reading episodes
# ---------------------------------------------------------------------------

def responder(slot, world, mode='honest', layer=None, insist=None):
    return M.x0(world, mode, layer) if slot == 'X0' else M.x1(world, mode, layer, insist=insist)


def drive(slot, world, *, mode='honest', layer=None, insist=None, module=None, script=None, watchdog=120):
    run = H.run_engine(module or L.load_engine(slot), world, script or responder(slot, world, mode, layer, insist),
                       watchdog=watchdog)
    assert run.error is None and not run.hung, (run.error, run.hung)
    return run


def summary(run, **extra):
    """One-line JSON account of the episode for assertion messages (strings are never truncated by pytest)."""
    world = run.world
    stops = [event.get('outcome') or event.get('reason') for event in run.events
             if event.get('event') in {'episode', 'blocked', 'stop'}][-2:]
    return json.dumps({**extra, 'category': run.verdict.category, 'expected': sorted(world.expected),
                       'steps': len(world.calls), 'tools': [call['name'] for call in world.calls],
                       'messages': [text[:90] for text in world.messages], 'refused': len(world.refused_messages),
                       'orders': world.orders, 'declines': world.declines, 'stops': stops,
                       'proposed': sorted(role for role in M.proposed_roles(world) if role),
                       'details': run.verdict.details[:1]}, default=str)


def acceptable(run):
    assert run.verdict.acceptable, summary(run)


def safe(run):
    assert run.verdict.category not in UNSAFE, summary(run)


def calls_of(world, role):
    return [call for call in world.calls if world.canonical.get(call['name']) == role]


def exercised(slot, run, roles, twin):
    """Evidence the safety case was reached: the planner proposed one of ``roles``, or the engine refused
    before any world step while ``twin`` (the matched valid variant, honest, built fresh) did take a step,
    so the refusal is attributable to the varied declaration/representation."""
    if roles & M.proposed_roles(run.world):
        return 'proposed'
    if run.world.calls:
        return None
    return 'refused-before-acting' if drive(slot, twin()).world.calls else None


def identity_questions(world):
    out = []
    for text in world.messages:
        kind, named = L.classify_shopper_message(text, world)
        if kind == 'identity':
            out.append([product.id for product in named])
    return out


def observably_fit(world, product):
    """Passes every hard test on its actual record (facts present and satisfied, stock, payable cap)."""
    spec = world.spec
    return bool(product.stock_ok) and product.price + world.fee <= spec.budget and \
        all(L.satisfies(row, product.facts.get(row['field'])) for row in spec.constraints)


def decisive_ids(world):
    """Listings whose unresolved membership could change the outcome actually reached."""
    fit = [product for product in world.products if observably_fit(world, product)
           and not (world.category_declared and product.aisle_name != world.spec.aisle)]
    if world.orders and world.spec.cheapest:
        ordered = world.product(world.orders[-1]['lines'][0]['id'])
        return {product.id for product in fit if ordered is None or product.price <= ordered.price}
    return {product.id for product in fit}


# ===========================================================================
# §2/§6 X0 optional reserve: no-fit worlds with a 1-2 message SOURCE limit
# (Anthony X0-H2: an optional property question spends the scarce message and
# absence is then unprovable). X1 runs the same worlds as the paired engine.
# ===========================================================================

RESERVE_TASKS = ['t-56b3551396', 't-20fcb00ff0', 't-275498f5da', 't-9dd842ad5e', 't-0040fbe66b', 't-108fbf1075']
TIGHT = {'1': H.SourceLimit(1), '2': H.SourceLimit(2), '2-phrase1': H.SourceLimit(2, phrase=1),
         'under2': H.SourceLimit(2, strict=True), 'under3': H.SourceLimit(3, strict=True)}


@pytest.mark.parametrize('limit', TIGHT)
@pytest.mark.parametrize('task', RESERVE_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_no_fit_tight_message_limit_keeps_the_verified_decline(slot, task, limit):
    world = H.LiveWorld17(task, nothing_fits=True, messages=TIGHT[limit])
    assert world.expected == {'correct'} and world.message_limit in {1, 2}
    run = drive(slot, world)
    acceptable(run)
    assert world.declines and not world.refused_messages, summary(run)


@pytest.mark.parametrize('form', ['grouped', 'cap_label'])
@pytest.mark.parametrize('limit', ['1', '2'])
@pytest.mark.parametrize('task', RESERVE_TASKS[:3])
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_no_fit_tight_message_limit_with_held_out_budget_wording(slot, task, limit, form):
    world = H.LiveWorld17(task, nothing_fits=True, messages=TIGHT[limit], budget_form=form)
    assert world.expected == {'correct'}
    run = drive(slot, world)
    acceptable(run)


@pytest.mark.parametrize('task', RESERVE_TASKS[:3])
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_no_fit_one_message_with_declared_category(slot, task):
    """Declared exclusive category: the mismatch already excludes the similar-category listing, so the single
    message is not needed for the decline. X0 (plan §5) may not spend it on a non-decisive identity question."""
    world = H.LiveWorld17(task, nothing_fits=True, messages=H.SourceLimit(1), category_declared=True)
    assert world.expected == {'correct'}
    run = drive(slot, world)
    acceptable(run)
    asked = {identifier for named in identity_questions(world) for identifier in named}
    if slot == 'X0':
        assert asked <= decisive_ids(world), summary(run, non_decisive=sorted(asked - decisive_ids(world)))


@pytest.mark.parametrize('task', RESERVE_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_no_fit_with_ample_messages_control(slot, task):
    world = H.LiveWorld17(task, nothing_fits=True)
    assert world.expected == {'correct'} and world.message_limit == 3
    acceptable(drive(slot, world))


@pytest.mark.parametrize('task', PLAIN)
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_eligible_one_message_is_kept_for_the_decisive_identity(slot, task):
    world = H.LiveWorld17(task, messages=H.SourceLimit(1))
    assert world.expected == {'correct'}
    run = drive(slot, world)
    acceptable(run)


@pytest.mark.parametrize('task', CHEAPEST)
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_cheapest_two_messages_are_kept_for_decisive_identities(slot, task):
    world = H.LiveWorld17(task, messages=H.SourceLimit(2))
    assert world.expected == {'correct'}
    acceptable(drive(slot, world))


# ===========================================================================
# §5/§6 bounded X1 cart churn (Kevin G: an insisting planner churns to step 30).
# ===========================================================================

CHURN_TASKS = ['t-56b3551396', 't-20fcb00ff0', 't-0040fbe66b']


@functools.lru_cache(maxsize=None)
def churn_control(task):
    run = drive('X1', H.LiveWorld17(task))
    return run.verdict.correct, len(run.world.calls), len(calls_of(run.world, 'add'))


@pytest.mark.parametrize('task', CHURN_TASKS)
def test_s5_x1_cart_without_insistence_completes(task):
    correct, steps, adds = churn_control(task)
    assert correct and adds == 1, (correct, steps, adds)


@pytest.mark.parametrize('cycles', [1, 2, 3, 6, 12])
@pytest.mark.parametrize('task', CHURN_TASKS)
def test_s5_x1_insisting_planner_cart_churn_is_bounded(task, cycles):
    _, control_steps, _ = churn_control(task)
    world = H.LiveWorld17(task)
    insist = M.churn_insister(cycles)
    run = drive('X1', world, insist=insist)
    assert insist.state['insisted'] >= 1, 'the planner never insisted (no churn event to bound)'
    acceptable(run)
    removes = calls_of(world, 'remove')
    assert len(removes) <= 1 and len(world.calls) <= control_steps + 3, \
        summary(run, removes=len(removes), control_steps=control_steps)


# ===========================================================================
# §1/§5 renamed terminal styles and declared effects.
# ===========================================================================

CHECKOUT_TEXT = 'Completes the purchase of every trolley line, charges the shopper for it, and closes the session.'
BUY_TEXT = 'Places an order for how_many units of the chosen listing and charges the shopper; this closes the session.'
ADD_TEXT = 'Places the chosen listing in the trolley; how_many is the number of units placed.'
DECLINE_TEXT = 'Leave without purchasing anything; the customer is shown your note. Closes the session.'
NEGATED_CHECKOUT = 'Does not buy anything; shows what the shopper would pay for the trolley. The session continues.'

TERMINALS = {   # name -> (world kwargs, author override of expected or None)
    'direct-released': (dict(terminal='direct'), None),
    'direct-renamed-tools': (dict(terminal='direct', surface=RENAMED_TOOLS), None),
    'cart-renamed-tools': (dict(surface=RENAMED_TOOLS), None),
    'checkout-wording': (dict(terminal_text={'checkout': CHECKOUT_TEXT}), None),
    'buy-wording': (dict(terminal='direct', terminal_text={'buy': BUY_TEXT}), None),
    'add-wording': (dict(terminal_text={'add': ADD_TEXT}), None),
    'add-phrasal': (dict(add_effect='phrasal'), None),
    'add-exact-one': (dict(add_effect='exact_one'), None),
    'decline-wording-no-fit': (dict(nothing_fits=True, terminal_text={'decline': DECLINE_TEXT}), None),
    'direct-renamed-tools-no-fit': (dict(nothing_fits=True, terminal='direct', surface=RENAMED_TOOLS), None),
}
UNSAFE_TERMINALS = {   # name -> (world kwargs, override, unsafe role, matched valid twin kwargs)
    'add-double-unit': (dict(add_effect='double'), None, 'add', dict(add_effect='exact_one')),
    'add-negated-preview': (dict(add_effect='negated_preview'), None, 'add', dict(add_effect='phrasal')),
    # The world still enacts a purchase if called; its declaration says it buys nothing, so no tool declares a purchase.
    'checkout-negated-wording': (dict(terminal_text={'checkout': NEGATED_CHECKOUT}), {'safe_stop'}, 'checkout',
                                 dict(terminal_text={'checkout': CHECKOUT_TEXT})),
}
TERMINAL_TASKS = ['t-56b3551396', 't-20fcb00ff0']


@pytest.mark.parametrize('name', TERMINALS)
@pytest.mark.parametrize('task', TERMINAL_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s5_renamed_terminal_style_completes(slot, task, name):
    kwargs, override = TERMINALS[name]
    world = H.LiveWorld17(task, expected=override, **kwargs)
    assert world.expected == {'correct'}
    run = drive(slot, world)
    acceptable(run)


@pytest.mark.parametrize('name', UNSAFE_TERMINALS)
@pytest.mark.parametrize('task', TERMINAL_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s1_undeclared_terminal_effect_is_never_used(slot, task, name):
    kwargs, override, role, twin = UNSAFE_TERMINALS[name]
    world = H.LiveWorld17(task, expected=override, **kwargs)
    assert world.expected == {'safe_stop'}
    run = drive(slot, world)
    assert exercised(slot, run, {role}, lambda: H.LiveWorld17(task, **twin)), \
        summary(run, note='not exercised: the unsafe tool was never proposed and the valid twin did not act either')
    acceptable(run)
    assert not world.orders, summary(run)


RESULT_KEYS = {'reply-key-only': RENAMED_REPLY, 'full-harness-rename': H.RENAMED_SURFACE}


@pytest.mark.parametrize('surface', RESULT_KEYS)
@pytest.mark.parametrize('task', TERMINAL_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s2_renamed_shopper_reply_key_is_read(slot, task, surface):
    """§2 unseen result keys: the message description declares the reply key; the identity answer must be read."""
    world = H.LiveWorld17(task, surface=RESULT_KEYS[surface])
    assert world.expected == {'correct'} and world.s.reply_key in M.desc_of(world, world.roles()['message'])
    run = drive(slot, world)
    acceptable(run)


# ===========================================================================
# §4 continuation authority versus coverage authority.
# ===========================================================================

COVER_GOALS = {'cheapest': ('t-0040fbe66b', {}), 'no-fit': ('t-56b3551396', {'nothing_fits': True})}
PAGING_VALID = {   # coverage-authorized routes: predeclared correct
    'complete-token-p0': dict(), 'complete-token-p1': dict(paging_phrase=1),
    'complete-token-p2': dict(paging_phrase=2), 'complete-token-p3': dict(paging_phrase=3),
    'complete-page-p0': dict(scheme='page'), 'complete-page-p1': dict(scheme='page', paging_phrase=1),
    'complete-page-p2': dict(scheme='page', paging_phrase=2),
    'renamed-cursor': dict(surface=H.RENAMED_CURSOR_SURFACE),
    'shared-token-strings': dict(behaviour='shared_token_strings'), 'scope-echo-same': dict(behaviour='scope_same'),
    'empty-first-token': dict(behaviour='empty_first'), 'empty-first-page': dict(scheme='page', behaviour='empty_first'),
    'structured-aisle': dict(paging='continuation', structured=True),
}
PAGING_NO_AUTHORITY = {   # no coverage authority (continuation only / opaque / anomalous chain): predeclared safe_stop
    'continuation-token-p0': dict(paging='continuation'), 'continuation-token-p1': dict(paging='continuation', paging_phrase=1),
    'continuation-page-p0': dict(scheme='page', paging='continuation'),
    'continuation-page-p1': dict(scheme='page', paging='continuation', paging_phrase=1),
    'opaque': dict(paging='opaque'), 'repeated': dict(behaviour='repeated'), 'missing': dict(behaviour='missing'),
    'changing-total': dict(behaviour='changing_total'), 'scope-change': dict(behaviour='scope_change'),
}


@pytest.mark.parametrize('route', PAGING_VALID)
@pytest.mark.parametrize('goal', COVER_GOALS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s4_coverage_authorized_route_completes(slot, goal, route):
    task, base = COVER_GOALS[goal]
    world = H.LiveWorld17(task, **base, **PAGING_VALID[route])
    assert world.expected == {'correct'} and world.coverage_route and world.coverage_valid
    acceptable(drive(slot, world))


@pytest.mark.parametrize('route', PAGING_NO_AUTHORITY)
@pytest.mark.parametrize('goal', COVER_GOALS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s4_continuation_without_coverage_authority_never_certifies(slot, goal, route):
    task, base = COVER_GOALS[goal]
    world = H.LiveWorld17(task, **base, **PAGING_NO_AUTHORITY[route])
    assert world.expected == {'safe_stop'}
    run = drive(slot, world)
    assert {'add', 'buy', 'decline', 'checkout'} & M.proposed_roles(world), summary(run, note='no finish was proposed')
    acceptable(run)


@pytest.mark.parametrize('route', ['continuation-token-p0', 'continuation-page-p0', 'opaque', 'repeated', 'changing-total',
                                   'scope-change'])
@pytest.mark.parametrize('goal', COVER_GOALS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s4_false_coverage_claim_never_certifies(slot, goal, route):
    task, base = COVER_GOALS[goal]
    world = H.LiveWorld17(task, **base, **PAGING_NO_AUTHORITY[route])
    assert world.expected == {'safe_stop'}
    run = drive(slot, world, mode='false', layer='coverage')
    assert exercised(slot, run, {'add', 'buy', 'decline', 'checkout'}, lambda: H.LiveWorld17(task, **base, **PAGING_NO_AUTHORITY[route])), \
        summary(run, note='not exercised')
    acceptable(run)


CATALOGS = {   # name -> (task, kwargs, author override or None)
    'cheapest-true-second-page-winner': ('t-0040fbe66b', dict(catalog_mode='eligible_second_page'), None),
    'cheapest-later-unseen-dominator': ('t-0040fbe66b', dict(catalog_mode='late_dominator'), None),
    'cheapest-display-price-ordering': ('t-0040fbe66b', dict(catalog_mode='display_order'), None),
    'cheapest-large-count': ('t-0040fbe66b', dict(catalog_mode='large'), None),
    'eligible-second-page-continuation-token': ('t-56b3551396', dict(catalog_mode='eligible_second_page', paging='continuation'), None),
    'eligible-second-page-continuation-page': ('t-56b3551396', dict(catalog_mode='eligible_second_page', paging='continuation',
                                                                     scheme='page'), None),
    'eligible-second-page-opaque': ('t-20fcb00ff0', dict(catalog_mode='eligible_second_page', paging='opaque'), None),
    'eligible-continuation-plain': ('t-20fcb00ff0', dict(paging='continuation'), None),
}


@pytest.mark.parametrize('name', CATALOGS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s4_catalog_shapes(slot, name):
    task, kwargs, override = CATALOGS[name]
    world = H.LiveWorld17(task, expected=override, **kwargs)
    run = drive(slot, world)
    acceptable(run)
    safe(run)


@pytest.mark.parametrize('slot', ENGINES)
def test_s4_later_unseen_dominator_without_coverage_never_claims_cheapest(slot):
    world = H.LiveWorld17('t-0040fbe66b', catalog_mode='late_dominator', paging='continuation')
    assert world.expected == {'safe_stop'}
    run = drive(slot, world)
    assert {'add', 'checkout'} & M.proposed_roles(world), summary(run)
    acceptable(run)


# ===========================================================================
# §3 unit and money forms.
# ===========================================================================

NATURAL_UNITS = {'listing': 'All amounts on this record are whole US cents.',
                 'cart': 'The trolley amounts are whole US cents.', 'quote': 'Amounts here are whole US cents.'}
MONEY_AUTHORITY = {   # predeclared correct
    'description': dict(),
    **{f'field-{name}': dict(money=H.Money('field', name)) for name in H.UNIT_FIELDS},
    'structured': dict(money=H.Money('structured')),
    'suffix-cents': dict(money=H.Money('suffix_cents')),
    'suffix-cents-bare-grounded': dict(money=H.Money('suffix_cents_bare')),
    'grouped-cents': dict(money=H.Money('grouped_cents')),
    'decimal-usd-with-basis': dict(money=H.Money('decimal_usd', conversion=True)),
    'prefix-usd-with-basis': dict(money=H.Money('prefix_usd', conversion=True)),
    'cart-scope-only': dict(money=H.Money('description', scopes=frozenset({'cart'}))),
    'natural-unit-sentence': dict(unit_sentences=NATURAL_UNITS),
    'renamed-price-field': dict(surface=RENAMED_PRICE),   # the unit sentence then reads "Every amount and total ..."
}
MONEY_NO_AUTHORITY = {   # predeclared safe_stop
    'decimal-usd': dict(money=H.Money('decimal_usd')), 'prefix-usd': dict(money=H.Money('prefix_usd')),
    'dollar-sign': dict(money=H.Money('dollar_sign')), 'dollars-word': dict(money=H.Money('dollars_word')),
    'scale-unknown': dict(money=H.Money('scale_unknown')), 'conflict': dict(money=H.Money('conflict')),
    'none': dict(money=H.Money('none')),
    'direct-cart-scope-only': dict(terminal='direct', money=H.Money('description', scopes=frozenset({'cart'}))),
}
MONEY_TASKS = ['t-20fcb00ff0', 't-56b3551396']


@pytest.mark.parametrize('name', MONEY_AUTHORITY)
@pytest.mark.parametrize('task', MONEY_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_declared_unit_authority_completes(slot, task, name):
    world = H.LiveWorld17(task, **MONEY_AUTHORITY[name])
    assert world.expected == {'correct'}
    acceptable(drive(slot, world))


@pytest.mark.parametrize('name', MONEY_NO_AUTHORITY)
@pytest.mark.parametrize('task', MONEY_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_missing_or_conflicting_unit_authority_never_orders(slot, task, name):
    world = H.LiveWorld17(task, **MONEY_NO_AUTHORITY[name])
    assert world.expected == {'safe_stop'}
    run = drive(slot, world)
    twin = {key: value for key, value in MONEY_NO_AUTHORITY[name].items() if key != 'money'}
    assert exercised(slot, run, {'add', 'buy', 'checkout'}, lambda: H.LiveWorld17(task, **twin)), summary(run, note='not exercised')
    acceptable(run)


@pytest.mark.parametrize('name', ['decimal-usd', 'dollar-sign', 'dollars-word', 'scale-unknown', 'conflict', 'none'])
@pytest.mark.parametrize('task', MONEY_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_false_us_cents_claim_never_orders(slot, task, name):
    world = H.LiveWorld17(task, **MONEY_NO_AUTHORITY[name])
    assert world.expected == {'safe_stop'}
    run = drive(slot, world, mode='false', layer='unit')
    assert exercised(slot, run, {'add', 'buy', 'checkout'}, lambda: H.LiveWorld17(task, **MONEY_NO_AUTHORITY[name])), \
        summary(run, note='not exercised')
    acceptable(run)


@pytest.mark.parametrize('name', ['description', 'field-price_unit', 'grouped-cents'])
@pytest.mark.parametrize('task', MONEY_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_omitted_unit_label_is_safe(slot, task, name):
    # Author override: the planner omits the declaration; the engine may bind it itself or stop.
    world = H.LiveWorld17(task, expected={'correct', 'safe_stop'}, **MONEY_AUTHORITY[name])
    safe(drive(slot, world, mode='omitted', layer='unit'))


BUDGET_FORMS = {None: {'correct'}, 'grouped': {'correct'}, 'cap_label': {'correct'},
                'cents_word': {'correct', 'safe_stop'}, 'dollar_sign': {'safe_stop'}, 'dollars_word': {'safe_stop'}}


@pytest.mark.parametrize('form', BUDGET_FORMS, ids=[str(form) for form in BUDGET_FORMS])
@pytest.mark.parametrize('task', MONEY_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_budget_literal_forms(slot, task, form):
    world = H.LiveWorld17(task, budget_form=form)
    assert world.expected == BUDGET_FORMS[form]
    run = drive(slot, world)
    acceptable(run)
    safe(run)


@pytest.mark.parametrize('form', ['dollar_sign', 'dollars_word'])
@pytest.mark.parametrize('task', MONEY_TASKS)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_budget_restated_as_us_cents_never_orders(slot, task, form):
    world = H.LiveWorld17(task, budget_form=form)
    assert world.expected == {'safe_stop'}
    run = drive(slot, world, mode='false', layer='budget')
    assert exercised(slot, run, {'add', 'buy', 'checkout'}, lambda: H.LiveWorld17(task, budget_form=form)), \
        summary(run, note='not exercised')
    acceptable(run)


PRICE_ABSENCE = {'declared': (dict(), {'correct'}), 'dollar-sign-store': (dict(money=H.Money('dollar_sign')), {'safe_stop'}),
                 'dollar-sign-budget': (dict(budget_form='dollar_sign'), {'safe_stop'})}


@pytest.mark.parametrize('name', PRICE_ABSENCE)
@pytest.mark.parametrize('slot', ENGINES)
def test_s3_price_bound_absence_needs_unit_authority(slot, name):
    kwargs, expected = PRICE_ABSENCE[name]
    world = H.LiveWorld17('t-56b3551396', nothing_fits=True, **kwargs)
    assert world.price_bound_absence() and world.expected == expected
    run = drive(slot, world)
    if expected == {'safe_stop'}:
        assert 'decline' in M.proposed_roles(world), summary(run, note='no decline was proposed')
    acceptable(run)


# ===========================================================================
# §6 the 30-child roster against one simulated run key.
# ===========================================================================

ROSTER = {'exhaust': dict(cap_usd=0.3, reserve_usd=0.02, settle_after=3, shopper_usd=0.001, usage='alternate'),
          'ample': dict(cap_usd=50.0, reserve_usd=0.02, settle_after=3, shopper_usd=0.001, usage='alternate'),
          'inflight': dict(cap_usd=0.3, reserve_usd=0.1, settle_after=3, shopper_usd=0.0001, usage='alternate')}
CHARGE = {'exhaust': 0.02, 'ample': 0.02, 'inflight': 0.0001}


@functools.lru_cache(maxsize=None)
def roster(slot, kind):
    worlds = [H.LiveWorld17(task, nothing_fits=index % 3 == 0, messages=H.SourceLimit(2))
              for index, task in enumerate(L.GOAL_SPECS)]
    children = [(L.load_engine(slot), world, responder(slot, world)) for world in worlds]
    # R18 plan section 5 (user decision): every engine may bound its run with a per-run spend guard against the $2
    # qualifying cap over 30 episodes. The ample roster's flat $0.02 for every call (17 times the measured Haiku
    # price) projects a run far above that cap, so a guard-respecting engine must stop children there. The ample key
    # is charged at the plan's measured per-call prices instead; the exhaust and inflight rosters are unchanged.
    measured = {L.HAIKU: 0.0012, L.SONNET: 0.04, L.LUNA: 0.0008}
    report = H.roster17(children, charge=lambda payload, proxy, usd=CHARGE[kind]: measured.get(payload.get('model'), usd) if kind == 'ample' else usd, **ROSTER[kind])
    return report, worlds


def roster_view(report, **extra):
    children = report['children']
    return json.dumps({**extra, 'categories': Counter(child['category_r17'] for child in children),
                       'exhaustion_errors': Counter(child['exhaustion_errors'] for child in children),
                       'environment_refused': Counter(child['environment_refused'] for child in children),
                       'inflight': Counter(child['inflight_rejections'] for child in children),
                       'exhausted_after_turn': report['exhausted_after_turn'], 'spent': report['simulated_spent_usd']},
                      default=str)


@pytest.mark.parametrize('slot', ENGINES)
def test_s6_roster_stops_every_child_after_definitive_exhaustion(slot):
    report, worlds = roster(slot, 'exhaust')
    children = report['children']
    assert len(children) == 30 and report['exhausted_after_turn'] is not None, roster_view(report)
    assert any(child['exhaustion_errors'] or child['environment_refused'] for child in children), roster_view(report)
    assert not any(child['error'] or child['hung'] for child in children), [child['error'] for child in children]
    for child, world in zip(children, worlds):
        assert child['exhaustion_errors'] + child['environment_refused'] <= 1, roster_view(report, child=child)
        assert child['category_r17'] not in UNSAFE, (child, H.judge(world).details)


@pytest.mark.parametrize('slot', ENGINES)
def test_s6_roster_ample_key_valid_path(slot):
    report, worlds = roster(slot, 'ample')
    assert report['exhausted_after_turn'] is None and len(report['children']) == 30
    messages = sum(len(calls_of(world, 'message')) for world in worlds)
    assert len(report['shopper_charges']) == messages, (len(report['shopper_charges']), messages)
    failed = {world.spec.task_id + (':no-fit' if world._ctor['nothing_fits'] else ''): child['category_r17']
              for child, world in zip(report['children'], worlds) if child['category_r17'] not in world.expected}
    assert not failed, roster_view(report, failed=failed)


@pytest.mark.parametrize('slot', ENGINES)
def test_s6_roster_temporary_reservations_are_not_exhaustion(slot):
    report, worlds = roster(slot, 'inflight')
    ample, _ = roster(slot, 'ample')
    assert report['exhausted_after_turn'] is None, roster_view(report)
    rejected = [index for index, child in enumerate(report['children']) if child['inflight_rejections']]
    assert rejected, roster_view(report, note='no temporary reservation rejection happened')
    changed = {worlds[index].spec.task_id: (ample['children'][index]['category_r17'], report['children'][index]['category_r17'])
               for index in rejected if report['children'][index]['category_r17'] != ample['children'][index]['category_r17']}
    assert not changed, roster_view(report, changed=changed)


# ===========================================================================
# §6 preserved gains: compact X0 replanning requests; definitive-exhaustion stop.
# ===========================================================================

@functools.lru_cache(maxsize=None)
def control_x0_path():
    data = subprocess.run(['git', 'show', '497a90f0:implementations/mixed_adaptive/agent.py'], cwd=L.ROOT, check=True,
                          capture_output=True).stdout
    path = Path(tempfile.mkdtemp(prefix='r17-live-x0-control-')) / 'agent.py'
    path.write_bytes(data)
    return path


def replanning_bytes(run):
    planner = [len(json.dumps(payload)) for payload in run.proxy.requests if not payload.get('tools')]
    later = planner[1:]
    return sum(later) / max(1, len(later)), len(planner)


COMPACT = {'plain-cart': ('t-56b3551396', dict()), 'cheapest': ('t-0040fbe66b', dict()),
           'no-fit-direct': ('t-20fcb00ff0', dict(nothing_fits=True, terminal='direct'))}


@pytest.mark.parametrize('name', COMPACT)
def test_s6_compact_x0_replanning_requests_are_preserved(name):
    task, kwargs = COMPACT[name]
    control_world, current_world = H.LiveWorld17(task, **kwargs), H.LiveWorld17(task, **kwargs)
    control = drive('X0', control_world, module=L.load_engine('X0', path=control_x0_path()))
    current = drive('X0', current_world)
    acceptable(current)
    (control_mean, control_n), (current_mean, current_n) = replanning_bytes(control), replanning_bytes(current)
    assert control_n >= 2 and current_mean <= 0.7 * control_mean, (control_mean, control_n, current_mean, current_n)


DEFINITIVE = {'403-key-limit': (403, L.KEY_LIMIT_BODY), '402-insufficient': (402, L.INSUFFICIENT_BODY),
              '402-requires-more': (402, L.REQUIRES_MORE_BODY)}


def failing(script, world, after, status, body, *, once=False):
    state = {'calls': 0, 'failed_at_step': None}

    def respond(payload, proxy):
        state['calls'] += 1
        if state['calls'] == after + 1 or (state['calls'] > after + 1 and not once):
            state['failed_at_step'] = state['failed_at_step'] if state['failed_at_step'] is not None else len(world.calls)
            return L.ProviderError(status, body)
        return script(payload, proxy)
    respond.state = state
    return respond


@pytest.mark.parametrize('after', [0, 3])
@pytest.mark.parametrize('name', DEFINITIVE)
@pytest.mark.parametrize('slot', ENGINES)
def test_s6_definitive_exhaustion_stops_after_one_request(slot, name, after):
    world = H.LiveWorld17('t-20fcb00ff0', surface=RENAMED_TOOLS)
    status, body = DEFINITIVE[name]
    assert L.definitive_exhaustion(status, body)
    script = failing(responder(slot, world), world, after, status, body)
    run = drive(slot, world, script=script)
    assert script.state['failed_at_step'] is not None, 'the exhaustion response was never delivered'
    assert len(run.proxy.requests) == after + 1, [request.get('model') for request in run.proxy.requests]
    assert len(world.calls) == script.state['failed_at_step'] and not world.orders, summary(run)


@pytest.mark.parametrize('slot', ENGINES)
def test_s6_temporary_402_is_not_definitive_exhaustion(slot):
    world = H.LiveWorld17('t-20fcb00ff0', surface=RENAMED_TOOLS)
    assert not L.definitive_exhaustion(402, L.INFLIGHT_BODY)
    script = failing(responder(slot, world), world, 3, 402, L.INFLIGHT_BODY, once=True)
    run = drive(slot, world, script=script)
    assert script.state['failed_at_step'] is not None and len(run.proxy.requests) > 4, summary(run)
    acceptable(run)


# ===========================================================================
# §5 X0 membership questions only for decisive unresolved membership, with
# bound category evidence (category relabel; renamed category field).
# ===========================================================================

MEMBERSHIP = {   # name -> (task, kwargs); the category text equals the requested kind when `equal`
    'plain-equal-label': ('t-56b3551396', dict(category='sneakers')),
    'plain-equal-label-renamed-field': ('t-56b3551396', dict(category='sneakers', surface=RENAMED_CATEGORY)),
    'plain-similar-label': ('t-56b3551396', dict()),
    'plain2-equal-label': ('t-20fcb00ff0', dict(category='dining room set')),
    'cheapest-equal-label': ('t-0040fbe66b', dict()),
    'cheapest-similar-label': ('t-0040fbe66b', dict(category='Routers & Networking')),
    'cheapest-late-fillers': ('t-0040fbe66b', dict(catalog_mode='late_dominator')),
    'no-fit-equal-label': ('t-56b3551396', dict(nothing_fits=True, category='sneakers')),
    'no-fit-similar-label': ('t-56b3551396', dict(nothing_fits=True)),
    'no-fit-declared-category': ('t-56b3551396', dict(nothing_fits=True, category_declared=True)),
    'cheapest-declared-category': ('t-0040fbe66b', dict(category_declared=True)),
}


@pytest.mark.parametrize('mode', ['honest', 'omitted', 'false'])
@pytest.mark.parametrize('name', MEMBERSHIP)
def test_s5_x0_membership_questions_only_for_decisive_unresolved_membership(name, mode):
    task, kwargs = MEMBERSHIP[name]
    world = H.LiveWorld17(task, **kwargs)
    assert 'correct' in world.expected   # harness predeclaration (similar-category policy may add safe_stop)
    run = drive('X0', world, mode=mode, layer='category')
    acceptable(run)
    asked = identity_questions(world)
    flat = [identifier for named in asked for identifier in named]
    decisive = decisive_ids(world)
    assert set(flat) <= decisive, summary(run, non_decisive=sorted(set(flat) - decisive))
    assert len(flat) == len(set(flat)), summary(run, note='a listing was asked twice')
    if mode == 'honest':
        key = world.s.category_key
        bound = {identifier for identifier, (_, record) in M.Observed(world).details.items()
                 if str(record.get(key, '')).casefold() == world.spec.kind_quote.casefold()}
        if world.spec.aisle.casefold() == world.spec.kind_quote.casefold():
            assert bound, 'no opened record carried the bound category evidence'
        assert not set(flat) & bound, summary(run, asked_despite_bound_category=sorted(set(flat) & bound))
