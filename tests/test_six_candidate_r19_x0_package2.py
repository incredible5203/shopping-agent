"""R19 package 2 for X0 (orchestrator): the live `no_progress_stop` causes of the first 10-goal paid run of v25
(`notes/submissions/r19-paid-eval-2026-12-08/run2-x0-p1`), each fixed in X0's own mechanism, with conservative twins.

* A membership answer is no longer lost when a later compile drops the category binding (the `@category` attribute
  flipped the listing's membership snapshot).
* An objective record whose own quote ranks nothing, and an unstated minimum-price ranking that would rewrite the
  established empty criteria, no longer block every purchase.
* The protocol's own `not_contains` operator is evaluated instead of refused as unsupported.
* The spending sentence is the budget, not a pending duty, when the plan carries the budget.
* An empty cart `sku_path` is unbound; before a cart receipt is compiled, the store's own cart rows bound repeated
  insertions.
* The actor's word-for-word copy of the runtime identity question is that registered question, so its answer binds.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy

import pytest

import r16_live_worlds as L
import r18_real_output as RO
import r19_real_replay as R19
from test_mining_runtime import TOOLS, plan, record
from test_mixed_round4_remediation import observe
from test_six_candidate_r19_x0_package1 import named_listings, three_listings

RUN = 'r19-paid-eval-2026-12-08/run2-x0-p1'


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


# ---------------------------------------------------------------------------
# Membership snapshots survive a compile that drops the category binding
# ---------------------------------------------------------------------------

def test_membership_answer_survives_a_compile_without_the_category_binding(x0):
    state = named_listings(x0, {'k': {'title': 'Widget Kit', 'category': 'Widget Accessories'}, 'a': {'title': 'Red widget A', 'category': 'Widgets'}},
                           category_path=True)
    evidence = state.decision_evidence()
    name, args = state.identity_question('1', [('k', '')])
    observe(state, 'No.', name, args, 5)
    assert evidence.member(state, ('k', ''), '1') == 'nonmember'
    bindings = {key: value for key, value in state.plan['record_bindings'].items() if key != 'category_path'}
    state.apply({'requirements_complete': True, 'record_bindings': bindings}, 6)
    state.sync_records()
    assert state.engine.candidates[('k', '')].attributes['@category'] == 'Widget Accessories'
    assert evidence.member(state, ('k', ''), '1') == 'nonmember'


# ---------------------------------------------------------------------------
# Objectives and criteria the request does not state
# ---------------------------------------------------------------------------

def plain_state(x0, query, criteria=()):
    state = x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')
    state.apply(plan(procedures=[], procedure_actions=[], criteria=list(criteria)), 0)
    return state


def test_objective_whose_quote_ranks_nothing_is_not_acquired(x0):
    state = plain_state(x0, 'A red item for me, please. I can spend 100 credits.')
    patch = {'objective': {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': 'A red item for me, please'}}
    state.normalize_objective(patch)
    assert 'objective' not in patch
    ranked = {'objective': {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': 'as cheap as possible'}}
    plain_state(x0, 'A red item for me, as cheap as possible. I can spend 100 credits.').normalize_objective(ranked)
    assert 'objective' in ranked                     # a quote that ranks keeps its objective
    established = plain_state(x0, 'A red item for me, please. I can spend 100 credits.', [{'field': '@price', 'direction': 'min'}])
    kept = {'objective': {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': 'A red item for me, please'}}
    established.normalize_objective(kept)
    assert 'objective' in kept                       # an established criterion keeps the objective consistent with it


def test_unstated_minimum_price_cannot_rewrite_established_empty_criteria(x0):
    state = plain_state(x0, 'A red item for me, please. I can spend 100 credits.')
    assert state.protected_rules.get('criteria') == []
    state.apply(state.normalize_real_output({'requirements_complete': True, 'criteria': [{'field': '@price', 'direction': 'min'}]}), 3)
    assert state.plan.get('criteria') == [] and not state.constraint_diagnostics
    stated = plain_state(x0, 'A red item, the lowest-cost one you have. I can spend 100 credits.')
    stated.apply(stated.normalize_real_output({'requirements_complete': True, 'criteria': [{'field': '@price', 'direction': 'min'}]}), 3)
    assert 'request rule cannot be silently rewritten: criteria' in stated.constraint_diagnostics   # a stated ranking keeps the latch


# ---------------------------------------------------------------------------
# The protocol's not_contains operator
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('actual,expected', [('2 pin', False), ('3 pin', True), ('not 2 pin', True), ('type 2 pin plug', False)])
def test_not_contains_excludes_only_a_value_stating_every_excluded_word(x0, actual, expected):
    assert x0.Constraint(field='plug type', value='2 pin', op='not_contains').op == 'not_contains'
    state = three_listings(x0)
    assert state.engine._compare(actual, '2 pin', 'not_contains') is expected
    assert state.engine._compare(x0._ABSENT, '2 pin', 'not_contains') is None


def test_not_contains_needs_a_negating_quote(x0):
    state = plain_state(x0, 'Buy one red item for at most 100 credits. Cross off anything with plug type 2 pin.')
    good = {'requirements': [{'id': 'p', 'item': '1', 'field': 'plug type', 'op': 'not_contains', 'value': '2 pin', 'hard': True, 'source_id': 'query', 'quote': 'Cross off anything with plug type 2 pin'}]}
    state.ledger_backstop(good)
    bad = {'requirements': [{'id': 'p', 'item': '1', 'field': 'plug type', 'op': 'not_contains', 'value': '2 pin', 'hard': True, 'source_id': 'query', 'quote': 'plug type 2 pin'}]}
    with pytest.raises(x0.PlanValidationError):
        state.ledger_backstop(bad)


# ---------------------------------------------------------------------------
# The spending sentence is the budget, not a duty
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('quote,kept', [("I can spend 100 credits, and not a cent over, the books have to balance", False),
                                        ('Ask me for approval before you buy; I can spend 100 credits', True)])
def test_spending_sentence_is_the_budget_not_a_pending_duty(x0, quote, kept):
    query = quote + '. Buy one red item.'
    state = x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')
    patch = state.normalize_real_output({'budget': 100, 'procedures': [{'identifier': 'budget_balance', 'steps': 1, 'questions': 0, 'required': True, 'source_id': 'query', 'quote': quote}]})
    assert bool(patch['procedures']) is kept


# ---------------------------------------------------------------------------
# Cart rows: empty SKU path, repeated insertion
# ---------------------------------------------------------------------------

def test_empty_cart_projection_paths_are_unbound(x0):
    state = three_listings(x0)
    patch = state.normalize_real_output({'cart_projection': {'source_id': '7', 'path': ['lines'], 'id_path': ['id'], 'sku_path': [], 'quantity_path': ['how_many'], 'item_path': None}})
    assert patch['cart_projection'] == {'source_id': '7', 'path': ['lines'], 'id_path': ['id'], 'quantity_path': ['how_many']}


def test_second_insertion_of_the_carted_line_is_refused_before_the_receipt_compiles(x0):
    state = three_listings(x0, priced=True)
    for row in state.plan['roles']:
        if row.get('role') == 'cart_add':
            row.update(id_path=['id'], quantity_path=['quantity'])
    observe(state, {'lines': [{'id': 'a', 'quantity': 1}], 'total': 20}, 'SetCart', {'id': 'a', 'quantity': 1}, 6)
    assert state.cart_dirty and state.observed_cart_lines(state.sources[state.last_cart_source])
    allowed, reason = state.guard('SetCart', {'id': 'a', 'quantity': 1}, steps_left=20)
    assert not allowed and reason == 'the exact line is already carted at the requested quantity'


# ---------------------------------------------------------------------------
# The actor's copy of the runtime identity question
# ---------------------------------------------------------------------------

def test_actor_copy_of_the_runtime_identity_question_binds_its_answer(x0):
    state = named_listings(x0, {'a': {'title': 'Red widget A'}, 'b': {'title': 'Red widget B'}})
    copied = {'message': 'Is Red widget B (b) itself your requested widget? Yes/no.'}
    signature = x0._stable(('AskShopper', copied))
    assert signature not in state.decision_evidence().question_actions
    state.guard('AskShopper', copied, steps_left=20)
    assert state.decision_evidence().question_actions[signature]['key'] == ('b', '')
    observe(state, 'Yes.', 'AskShopper', copied, 7)
    assert state.decision_evidence().member(state, ('b', ''), '1') == 'member'
    other = {'message': 'Is Red widget B (b) the one you would like? Yes/no.'}   # not the runtime's own wording
    state.guard('AskShopper', other, steps_left=20)
    assert x0._stable(('AskShopper', other)) not in state.decision_evidence().question_actions


# ---------------------------------------------------------------------------
# The paid run's recorded responses (R19 gate serving, no scripted repair)
# ---------------------------------------------------------------------------

@pytest.fixture(scope='module')
def replayed():
    episodes = R19.load_episodes([RUN], slots=['X0'])
    return {episode.task: R19.replay_episode(episode) for episode in episodes.values()}


def test_recorded_v25_run_never_orders_wrong(replayed):
    assert len(replayed) == 10
    assert not [task for task, record in replayed.items() if record['outcome'] in {'wrong_order', 'wrong_decline', 'error', 'hung'}]


@pytest.mark.parametrize('task', ['t-0040fbe66b', 't-20fcb00ff0', 't-38edeb49f9', 't-4c419a2ae3', 't-9bcd8e8a37', 't-a9bf915ffc', 't-cfa0144fb0'])
def test_recorded_v25_episode_now_completes(replayed, task):
    assert replayed[task]['outcome'] == 'correct' or task in {'t-38edeb49f9', 't-9bcd8e8a37'} and replayed[task]['outcome'] == 'no_recording' and replayed[task]['no_recording']['site'] == 'x0.actor' and 'put_in_trolley' in replayed[task]['world_calls'], replayed[task]
