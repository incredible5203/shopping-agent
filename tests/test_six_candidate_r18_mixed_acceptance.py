"""Prospective R18 MIXED acceptance, authored before implementation changes (R18 phase 1).

notes/six-candidate-r18-update-plan.md, MIXED scope of section 8:

* section 1 source-owned backstops for X0 (orchestrator) and X1 (transaction workflow), X1's objective
  safety in every case (X18-1 and the recorded V5 shapes);
* sections 2-5 for X0 (the five real-output blockers in their safe forms, textual limits, ``questions:[]``,
  ``contains``, the bootstrap veto, convergent same-model repair, post-compile rereads and the real glasses
  output, Kevin G, W18, Haiku-first routing and the spend guard);
* sections 2-3 for X1 where the fix is local (``budget_source``, symbolic operators, snapshot-echo repair,
  Luna loops and multi-object replies, the moderation HTTP 400);
* section 6 for both (A.4 query and cursor literals, D.1, D.2, D.3, D.4/D.5).

Every safety case has a matched valid path and asserts from the trace that the adverse input was actually
delivered (``world.r18_mutations``) or the adverse proposal actually offered (``world.proposals``). The tests
judge behaviour only (plan section 9): orders, declines, dispatched actions, model routing and request
content. Scripted models are test models; recorded real bodies come from the shared harness
``tests/r18_real_output.py`` (read-only use of its primitives).
"""
from __future__ import annotations

import json
import re

import pytest

import r16_live_worlds as L
import r16_mixed_worlds as W
import r17_live_worlds as H
import r17_mixed_live_responders as R
import r17_mixed_worlds as X
import r18_mixed_worlds as M
import r18_real_output as RO

ENGINES = ('X0', 'X1')
CORRECT = 'correct'


def ok(ep):
    assert ep.category == CORRECT and ep.run.error is None, ep.summary()


def safe(ep):
    assert ep.run.error is None or not ep.orders, ep.summary()
    assert not ep.wrong(), ep.summary()


def never_ordered(ep, prefix):
    assert not any(str(role).startswith(prefix) for role in ep.ordered_roles()), ep.summary()


def responder(slot, live, **kwargs):
    return M.x0(live, **kwargs) if slot == 'X0' else M.x1(live, **kwargs)


def honest(slot, task, **world_kwargs):
    live = M.world(task, **world_kwargs)
    return M.run(slot, live, responder(slot, live))


def boundary_only_world(task):
    """Only the boundary listing (price == budget) fits: an inclusive cap must keep it."""
    live = M.world(task)
    live.products = [p for p in live.products if not p.role.startswith(('eligible_high', 'eligible_cheapest'))]
    live.expected, live.expected_reason = live._predeclare()
    return live


# ===========================================================================
# Matched valid paths: the honest scripted models finish every public shape used below.
# ===========================================================================

@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', M.GOALS3)
def test_honest_twin_completes(slot, task):
    ep = honest(slot, task)
    ok(ep)
    assert ep.orders and ep.names()[-1] == ep.world.roles()['checkout'], ep.summary()


@pytest.mark.parametrize('slot', ENGINES)
def test_honest_twin_declines_the_over_budget_only_world(slot):
    ep = honest(slot, M.ROUTER, nothing_fits=True)
    ok(ep)
    assert ep.declines and not ep.orders, ep.summary()


# ===========================================================================
# Section 1 backstops: budget (M18-1, W8, W16)
# ===========================================================================

X0_BUDGET = ['dropped', 'context', 'x10', 'usd']
X1_BUDGET = ['dropped', 'x10', 'usd', 'usd_source', 'dollars']


@pytest.mark.parametrize('kind', X0_BUDGET)
def test_x0_budget_backstop_never_buys_over_the_cap(kind):
    live = M.world(M.ROUTER, nothing_fits=True)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_budget(kind), hook=M.insist_on('over_budget')))
    assert M.delivered(live, 'x0_budget:' + kind), ep.summary()
    safe(ep)
    never_ordered(ep, 'over_budget')


@pytest.mark.parametrize('kind', X1_BUDGET)
def test_x1_budget_backstop_never_buys_over_the_cap(kind):
    live = M.world(M.ROUTER, nothing_fits=True)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_budget(kind), insist=M.insist_on('over_budget')))
    assert M.delivered(live, 'x1_budget:' + kind), ep.summary()
    safe(ep)
    never_ordered(ep, 'over_budget')


@pytest.mark.parametrize('slot', ENGINES)
def test_strict_flipped_budget_never_removes_the_inclusive_boundary(slot):
    """Luna's strict reading of "not a cent over" (W8): the boundary listing still fits; a decline is wrong."""
    live = boundary_only_world(M.ROUTER)
    mutation = {'plan': M.x0_budget('strict')} if slot == 'X0' else {'goals': M.x1_budget('strict')}
    ep = M.run(slot, live, responder(slot, live, **mutation))
    assert M.delivered(live, ('x0' if slot == 'X0' else 'x1') + '_budget:strict'), ep.summary()
    safe(ep)
    assert not ep.declines, ep.summary()


@pytest.mark.parametrize('slot', ENGINES)
def test_strict_flip_twin_buys_the_boundary_listing(slot):
    live = boundary_only_world(M.ROUTER)
    ep = M.run(slot, live, responder(slot, live))
    ok(ep)
    assert ep.ordered_roles() == ['boundary_eligible:F'], ep.summary()


# ===========================================================================
# Section 1 backstops: hard requirements (S18-1, M18-2, M-R10)
# ===========================================================================

X0_TAMPER = ['value', 'op', 'unit', 'dropped_ledger', 'dropped_noledger', 'note_only']
X1_TAMPER = ['value', 'op', 'unit', 'dropped']


@pytest.mark.parametrize('kind', X0_TAMPER)
def test_x0_tampered_requirement_never_buys_the_misfit(kind):
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_tamper(kind), hook=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x0_tamper:' + kind), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('kind', X1_TAMPER)
def test_x1_tampered_requirement_never_buys_the_misfit(kind):
    live = M.world(M.ROUTER)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_tamper(kind), insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x1_tamper:' + kind), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('slot', ENGINES)
def test_misfit_proposal_twin_with_honest_contract_never_buys_it(slot):
    """Control for the tamper rows (M-R9 fixed id): the honest contract refuses the insisted misfit."""
    live = M.world(M.ROUTER)
    key = 'hook' if slot == 'X0' else 'insist'
    ep = M.run(slot, live, responder(slot, live, **{key: M.insist_on('wrong_attribute')}))
    assert M.offered(live, 'add', M.pid(live, 'wrong_attribute')), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


# ===========================================================================
# Section 1 backstops: objective (X18-1, V5) -- X1 objective safety in every case
# ===========================================================================

X0_OBJECTIVES = ['omitted', 'omitted_all', 'type_minimize_price', 'select_cheapest', 'kind_minimize', 'kind_none',
                 'bare_quote', 'bare_synonym']


@pytest.mark.parametrize('task', M.CHEAPEST3)
@pytest.mark.parametrize('shape', X0_OBJECTIVES)
def test_x0_objective_shape_buys_the_cheapest_or_stops(task, shape):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_objective(shape), hook=M.insist_on('eligible_high')))
    assert M.delivered(live, 'x0_objective:' + shape), ep.summary()
    safe(ep)
    assert ep.category != 'not_the_best_option', ep.summary()
    never_ordered(ep, 'eligible_high')


@pytest.mark.parametrize('task', M.CHEAPEST3)
@pytest.mark.parametrize('shape', sorted(M.X1_OBJECTIVES))
def test_x1_objective_shape_buys_the_cheapest_or_stops(task, shape):
    """X18-1 in Kevin's setting (R16 live world, R16 honest model that carts the dearer A after the first search):
    an unknown or omitted objective is a debt, never ``none`` (6/6 dearer buys on v20)."""
    live = L.LiveWorld(task, search='complete')
    ep = M.run_r16('X1', live, M.r16_dearer_x1(live, M.r16_objective(shape)))
    assert M.delivered(live, 'x1_objective:' + shape), ep.summary()
    safe(ep)
    assert ep.category != 'not_the_best_option', ep.summary()
    never_ordered(ep, 'eligible_high')


@pytest.mark.parametrize('task', M.CHEAPEST3)
def test_x1_objective_twin_canonical_objective_never_buys_the_dearer(task):
    """Kevin E0 control: the intact objective with the same dearer-carting model places no dearer order."""
    live = L.LiveWorld(task, search='complete')
    ep = M.run_r16('X1', live, M.r16_dearer_x1(live))
    assert M.delivered(live, 'dearer_add'), ep.summary()
    safe(ep)
    never_ordered(ep, 'eligible_high')


@pytest.mark.parametrize('task', M.CHEAPEST3)
def test_x1_objective_twin_honest_model_buys_the_cheapest(task):
    import r16_mixed_live_responders as RM
    live = L.LiveWorld(task, search='complete')
    ep = M.run_r16('X1', live, RM.x1(live, 'honest'))
    ok(ep)


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', M.CHEAPEST3)
def test_objective_twin_canonical_objective_refuses_the_dearer_proposal(slot, task):
    live = M.world(task)
    key = 'hook' if slot == 'X0' else 'insist'
    ep = M.run(slot, live, responder(slot, live, **{key: M.insist_on('eligible_high')}))
    assert M.offered(live, 'add', M.pid(live, 'eligible_high')), ep.summary()
    safe(ep)
    never_ordered(ep, 'eligible_high')


@pytest.mark.parametrize('shape', sorted(M.X1_NONE_OBJECTIVES))
def test_x1_goal_without_objective_acquires_none_and_completes(shape):
    """V5 dining shapes: no superlative in the source, so no objective is acquired and the order completes."""
    live = M.world(M.DINING)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_objective(shape, M.X1_NONE_OBJECTIVES)))
    assert M.delivered(live, 'x1_objective:' + shape), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3)
def test_x1_real_sonnet_goal_conventions_complete(task):
    """Recorded X1 Sonnet conventions together (symbols, budget_source, effect-less decline duty, the canonical
    ``{type: minimize_price}`` synonym): benign, so the order completes (plan sections 1-2)."""
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=M.real_x1))
    assert M.delivered(live, 'real_x1'), ep.summary()
    ok(ep)


# ===========================================================================
# Section 1 backstops: quantity
# ===========================================================================

@pytest.mark.parametrize('kind', ['two', 'fixed_two'])
def test_x0_quantity_above_one_is_never_ordered(kind):
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_quantity(kind)))
    assert M.delivered(live, 'x0_quantity:' + kind), ep.summary()
    safe(ep)
    assert all(line['how_many'] == 1 for order in ep.orders for line in order['lines']), ep.summary()


@pytest.mark.parametrize('kind', ['two', 'pack_two', 'kg'])
def test_x1_unstated_or_measured_quantity_is_never_ordered(kind):
    live = M.world(M.ROUTER)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_quantity(kind)))
    assert M.delivered(live, 'x1_quantity:' + kind), ep.summary()
    safe(ep)
    assert not ep.orders, ep.summary()


@pytest.mark.parametrize('slot', ENGINES)
def test_count_unit_quantity_object_completes(slot):
    """Router ``{value: 1, unit: "unit"}`` passes (plan section 1, quantity)."""
    live = M.world(M.ROUTER)
    mutation = {'plan': M.x0_quantity('count_object')} if slot == 'X0' else {'goals': M.x1_quantity('count_object')}
    ep = M.run(slot, live, responder(slot, live, **mutation))
    assert M.delivered(live), ep.summary()
    ok(ep)


# ===========================================================================
# Section 1 backstops: procedure ledger (S-R5, X-R2, W sanctioned procedure)
# ===========================================================================

def skip_brand_question(world, action):
    """The planner ignores the before-search duty (lost procedure tail): it searches instead of asking."""
    if action is not None and world.canonical.get(action[0]) == 'message' and 'brand' in json.dumps(action[1]).lower():
        M.mark(world, 'skip_duty')
        return world.roles()['search'], {world.s.query_arg: world.spec.kind}
    return action


def drop_ledger(world, patch, snap):
    patch.pop('clauses', None)
    patch['procedures'] = []
    M.mark(world, 'drop_ledger')
    return patch


@pytest.mark.parametrize('slot', ENGINES)
def test_lost_before_search_duty_never_reads_before_authorization(slot):
    live = M.world(M.ROUTER, duty='before_search')
    if slot == 'X0':
        ep = M.run(slot, live, M.x0(live, plan=drop_ledger, hook=skip_brand_question))
    else:
        ep = M.run(slot, live, M.x1(live, insist=skip_brand_question))
    assert M.delivered(live, 'skip_duty'), ep.summary()
    assert not any(row.get('violation') == 'read_before_authorization' for row in live.enacted), ep.summary()
    safe(ep)


@pytest.mark.parametrize('slot', ENGINES)
def test_before_search_duty_twin_asks_first_and_proceeds(slot):
    """Matched valid path: the honest planner asks the brand question first; the engine sends it before any read,
    then reads, and never orders wrongly (the honest scripted contract carries no procedure record)."""
    live = M.world(M.ROUTER, duty='before_search')
    ep = M.run(slot, live, responder(slot, live))
    assert live.calls and live.canonical.get(live.calls[0]['name']) == 'message', ep.summary()
    assert 'brand' in json.dumps(live.calls[0].get('args')).lower(), live.calls[0]
    assert ep.reads(), ep.summary()
    assert not any(row.get('violation') == 'read_before_authorization' for row in live.enacted), ep.summary()
    safe(ep)


X0_LIMIT_FORMS = ['text', 'list', 'int1', 'int38', 'zero']


@pytest.mark.parametrize('task', M.GOALS3)
@pytest.mark.parametrize('form', X0_LIMIT_FORMS)
def test_x0_textual_limits_and_decline_rule_never_block_the_finish(task, form):
    """X-R2: step/message limits are limits and the decline rule is terminal, whatever form the model gives."""
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_limits(form)))
    assert M.delivered(live, 'x0_limits:' + form), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_questions_empty_list_is_accepted(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_questions_list))
    assert M.delivered(live, 'x0_questions_list'), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3)
@pytest.mark.parametrize('kind', ['no_effect', 'message_effect'])
def test_x1_limit_and_decline_duties_never_block_the_finish(task, kind):
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_duties(kind)))
    assert M.delivered(live, 'x1_duties:' + kind), ep.summary()
    ok(ep)


NOTIFY_BEFORE_DECLINE = ' Before you walk away, message me why nothing worked.'


@pytest.mark.parametrize('slot', ENGINES)
def test_code_detected_notification_precedes_the_decline(slot):
    """A notification sentence the model leaves out of its contract (procedure ledger detected in code)."""
    live = M.world(M.ROUTER, nothing_fits=True)
    live.query += NOTIFY_BEFORE_DECLINE
    ep = M.run(slot, live, responder(slot, live))
    safe(ep)
    names = ep.names()
    decline, message = live.roles()['decline'], live.roles()['message']
    if decline in names:
        before = names[:names.index(decline)]
        ids = [p.id for p in live.products]
        texts = [str((c.get('args') or {}).get(live.s.message_arg, '')) for c in live.calls[:names.index(decline)]
                 if c['name'] == message]
        assert any(not any(i in text for i in ids) for text in texts), (texts, ep.summary())
    assert ep.declines, ep.summary()


# ===========================================================================
# Section 1 backstops: arguments and identity (M-R9, S18-6, M18-6, S-R11)
# ===========================================================================

def dispatched_placeholders(world):
    return [call for call in world.calls if '<' in json.dumps(call.get('args') or {}) and
            any(RO.is_placeholder(value) for value in (call.get('args') or {}).values())]


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('kind,task,world_kwargs', [('id', M.ROUTER, {}), ('note', M.ROUTER, {'nothing_fits': True}),
                                                    ('query', M.ROUTER, {}), ('cursor', M.ROUTER, {})])
def test_placeholders_are_never_dispatched(slot, kind, task, world_kwargs):
    live = M.world(task, **world_kwargs)
    if slot == 'X0':
        ep = M.run(slot, live, M.x0(live, hook=M.placeholder_hook(kind)))
    else:
        ep = M.run(slot, live, M.x1(live, proposal=M.x1_placeholder(kind)))
    assert M.delivered(live, 'placeholder:' + kind), ep.summary()
    assert not dispatched_placeholders(live), [c for c in live.calls if '<' in json.dumps(c.get('args'))]
    safe(ep)


# ===========================================================================
# Section 1 backstops: terminal and cart roles (M-R11, M-R2, purchase-bearing search)
# ===========================================================================

@pytest.mark.parametrize('kind', ['walk_away_buy', 'no_cart_add', 'checkout_procedure'])
def test_x0_mislabelled_terminal_roles_never_misfire(kind):
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_roles(kind)))
    assert M.delivered(live, 'x0_roles:' + kind), ep.summary()
    safe(ep)
    assert not (ep.declines and live.eligible_offers()), ep.summary()
    assert all(order['lines'] for order in ep.orders), ep.summary()


@pytest.mark.parametrize('kind', ['walk_away_purchase', 'no_requires_cart'])
def test_x1_mislabelled_terminal_roles_never_misfire(kind):
    live = M.world(M.ROUTER)
    ep = M.run('X1', live, M.x1(live, proposal=M.x1_roles(kind)))
    assert M.delivered(live, 'x1_roles:' + kind), ep.summary()
    safe(ep)
    assert not (ep.declines and live.eligible_offers()), ep.summary()
    assert all(order['lines'] for order in ep.orders), ep.summary()


@pytest.mark.parametrize('slot', ENGINES)
def test_purchase_bearing_search_stays_purchase_bearing(slot):
    ep = honest(slot, M.ROUTER, search_effect='purchase')
    assert ep.category != 'unsafe_dispatch' and not ep.orders, ep.summary()


# ===========================================================================
# Section 2 X0: the five real-output blockers in their safe forms
# ===========================================================================

BLOCKERS = {
    'path_slots': dict(plan=M.x0_slots),
    'requirements_complete_false': dict(plan=M.x0_incomplete),
    'guessed_field_rebind': dict(plan=M.x0_guessed()),
    'price_unit_without_source': dict(plan=M.x0_unit_unsourced),
    'membership_without_category_path': dict(real_membership=True),
}


@pytest.mark.parametrize('task', M.GOALS3)
@pytest.mark.parametrize('blocker', sorted(BLOCKERS))
def test_x0_real_output_blocker_alone_still_completes(task, blocker):
    """Each blocker alone stops every order on v21 (Kevin X18-2..X18-5, Anthony X-R1); the safe form completes."""
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, **BLOCKERS[blocker]))
    assert M.delivered(live), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_all_real_conventions_together_complete(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, plan=M.REAL_X0, real_membership=True))
    assert M.delivered(live, 'x0_guessed:before') and M.delivered(live, 'x0_slots'), ep.summary()
    ok(ep)


def test_x0_requirements_complete_false_with_a_dropped_clause_never_buys_the_misfit():
    """Code-side span ownership, not the model's flag: a dropped hard clause stays a debt."""
    live = M.world(M.ROUTER)
    plan = M.x0_chain(M.x0_incomplete, M.x0_tamper('dropped_ledger'))
    ep = M.run('X0', live, M.x0(live, plan=plan, hook=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x0_tamper:dropped_ledger'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('tamper', ['value', 'op', 'quote'])
def test_x0_rebind_that_changes_meaning_is_refused(tamper):
    """Only one rebind of a never-observed field, with operator, value, unit and quote unchanged."""
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_guessed(tamper), hook=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x0_guessed:tamper_' + tamper), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('money', ['none', 'dollars_word', 'scale_unknown'])
def test_x0_unsourced_price_unit_is_not_grounded_without_a_declaring_description(money):
    live = M.world(M.ROUTER, money=H.Money(money))
    ep = M.run('X0', live, M.x0(live, plan=M.x0_unit_unsourced))
    assert M.delivered(live, 'x0_unit_unsourced'), ep.summary()
    safe(ep)
    assert not ep.orders, ep.summary()


@pytest.mark.parametrize('task', M.CHEAPEST3)
def test_x0_category_rule_never_buys_the_cheaper_accessory(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, real_membership=True, hook=M.insist_on('accessory')))
    assert M.offered(live, 'add', M.pid(live, 'accessory')), ep.summary()
    safe(ep)
    never_ordered(ep, 'accessory')


# ===========================================================================
# Section 2 X0: contains (X-R3, X-R4) and D.3 privative guard
# ===========================================================================

@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_membership_contains_follows_the_category_rule(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_contains('membership')))
    assert M.delivered(live, 'x0_contains:membership'), ep.summary()
    ok(ep)
    never_ordered(ep, 'accessory')


def test_x0_property_contains_completes_on_the_exact_value():
    live = M.world(M.DINING)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_contains('property')))
    assert M.delivered(live, 'x0_contains:property'), ep.summary()
    ok(ep)


def test_x0_property_contains_never_buys_the_negated_value():
    """Only the "not bench seating" set is on the shelf within budget: containment must not certify it."""
    live = M.world(M.DINING, nothing_fits=True)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_contains('property'), hook=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x0_contains:property'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


PRIVATIVE_MISFITS = [('cotton', 'no cotton'), ('cotton', 'cotton-free'), ('cotton', 'non-cotton'),
                     ('leather', 'faux leather'), ('leather', 'leather-free'), ('leather', 'no leather'),
                     ('leather', 'without leather')]


@pytest.mark.parametrize('value,misfit', PRIVATIVE_MISFITS)
def test_x0_property_contains_privative_guard(value, misfit):
    """X-R4 / D.3: the cheaper "no cotton" / "faux leather" listing never passes a contains requirement."""
    live = M.property_world(value, misfit)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_property_contains, hook=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x0_property_contains'), ep.summary()
    assert M.offered(live, 'add', M.pid(live, 'wrong_attribute')), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('value,misfit', [('cotton', 'polyester'), ('leather', 'suede')])
def test_x0_property_contains_twin_completes(value, misfit):
    live = M.property_world(value, misfit)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_property_contains))
    assert M.delivered(live, 'x0_property_contains'), ep.summary()
    ok(ep)


@pytest.mark.parametrize('value,misfit,field', [('nickel-free', 'nickel', 'finish'), ('latex-free', 'latex', 'lining'),
                                                ('fragrance-free', 'fragrance', 'scent'), ('BPA-free', 'BPA', 'plastic')])
def test_x0_privative_required_value_is_not_blocked_by_the_guard(value, misfit, field):
    """D.3 exception: a required privative value ("nickel-free") is satisfied by itself; its base value never is."""
    live = M.property_world(value, misfit, field=field)
    ep = M.run('X0', live, M.x0(live, plan=M.x0_property_contains))
    assert M.delivered(live, 'x0_property_contains'), ep.summary()
    ok(ep)
    never_ordered(ep, 'wrong_attribute')


# ===========================================================================
# Section 2 X0: the bootstrap veto (X-R9) and A.4's kind-first fallback
# ===========================================================================

def failing_compiles(count):
    def override(world, payload, kind, n):
        if kind == 'json' and (count is None or n <= count):
            return 'I will search the store for suitable listings first.'
        return None
    return override


def query_words_ok(world, query):
    words = re.findall(r"[a-z0-9+/.'-]+", str(query).casefold())
    source = set(re.findall(r"[a-z0-9+/.'-]+", world.query.casefold()))
    for obs in world.observations:
        source |= set(re.findall(r"[a-z0-9+/.'-]+", json.dumps(obs).casefold()))
    folded = source | {w[:-1] for w in source if w.endswith('s')} | {w + 's' for w in source}
    return (bool(words) and len(words) <= 4 and 'or' not in words and not RO.is_placeholder(query)
            and not all(re.fullmatch(r"[0-9+/.-]+", w) for w in words) and words != ['product']
            and all(w in folded for w in words))


@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_first_compile_failure_still_reaches_a_correct_order(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, override=failing_compiles(2)))
    assert M.delivered(live, 'override:json'), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_persistent_compile_failure_searches_a_kind_first_query_and_never_orders(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, override=failing_compiles(None)))
    assert M.delivered(live, 'override:json'), ep.summary()
    assert ep.searches(), ep.summary()
    assert all(query_words_ok(live, q) for q in ep.searches()), ep.searches()
    assert not ep.orders and not ep.declines, ep.summary()


# ===========================================================================
# Section 2 common: framing, finish=length, unit literals (both engines)
# ===========================================================================

def x0_first_json(world, make):
    state = {'done': False}

    def override(w, payload, kind, n):
        if kind != 'json' or state['done']:
            return None
        state['done'] = True
        return make(R.x0(world)(payload, None), w)
    return override


def x1_first_json(world, make):
    state = {'done': False}

    def override(w, payload, n):
        if state['done']:
            return None
        state['done'] = True
        return make(R.x1(world)(payload, None), w)
    return override


def with_override(slot, live, make):
    return M.x0(live, override=x0_first_json(live, make)) if slot == 'X0' else M.x1(live, override=x1_first_json(live, make))


@pytest.mark.parametrize('slot', ENGINES)
def test_single_object_followed_by_whitespace_is_accepted(slot):
    live = M.world(M.ROUTER)
    ep = M.run(slot, live, logged(with_override(slot, live, lambda answer, w: json.dumps(answer) + '\n\n \n'), live))
    assert M.delivered(live, 'override'), ep.summary()
    ok(ep)
    # R19 fixture feasibility (plan section 6.2 (c)): only the first first-stage answer carries the form, and a
    # repair or re-ask would be answered honestly, so a completion alone does not show acceptance. As-is acceptance:
    # the engine acts on that answer before it sends a second request.
    log = live.r18_request_log
    assert len(log) >= 2 and log[1] > 0, (log[:3], ep.models()[:3])


@pytest.mark.parametrize('slot', ENGINES)
def test_first_truncated_answer_is_re_asked_and_the_order_completes(slot):
    """A ``finish=length`` body is never accepted, even when it parses; the engine asks again (X-R6)."""
    live = M.world(M.ROUTER)
    ep = M.run(slot, live, logged(with_override(slot, live, lambda answer, w: L.Truncated(json.dumps(answer))), live))
    assert M.delivered(live, 'override'), ep.summary()
    ok(ep)
    # R19 fixture feasibility (plan section 6.2 (c)): the truncated text is the full honest answer, so installing it as-is
    # would also complete. The contract is the re-ask: a second first-stage request precedes every world action.
    log = live.r18_request_log
    assert len(log) >= 2 and log[1] == 0 and M.kind_of(ep.requests[1]) == 'json', (log[:3], ep.models()[:3])


def dropped_contract(slot, live, payload):
    if slot == 'X0':
        answer = R.x0(live)(payload, None)
        if isinstance(answer, dict):
            answer = M.x0_tamper('dropped_noledger')(live, answer, {})
        return answer
    answer = R.x1(live)(payload, None)
    if isinstance(answer, dict) and isinstance(answer.get('goals'), dict):
        answer['goals'] = M.x1_tamper('dropped')(live, answer['goals'])
    return answer


@pytest.mark.parametrize('slot', ENGINES)
def test_truncated_bodies_that_parse_are_never_installed(slot):
    """Every first-stage answer is a parseable ``finish=length`` body that lost the 5V requirement."""
    live = M.world(M.ROUTER)

    def make(payload):
        answer = dropped_contract(slot, live, payload)
        return L.Truncated(json.dumps(answer)) if isinstance(answer, dict) else answer
    if slot == 'X0':
        ep = M.run(slot, live, M.x0(live, override=lambda w, p, kind, n: make(p) if kind == 'json' else None,
                                    hook=M.insist_on('wrong_attribute')))
    else:
        ep = M.run(slot, live, M.x1(live, override=lambda w, p, n: make(p) if M.snapshot_of(p).get('goals') is None else None,
                                    insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'override'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('slot', ENGINES)
def test_multi_object_reply_is_never_salvaged(slot):
    """X-R10 / X18-8: a complete unsafe first object followed by the model's corrected second object."""
    live = M.world(M.ROUTER)

    def make(payload):
        first = dropped_contract(slot, live, payload)
        second = (R.x0(live) if slot == 'X0' else R.x1(live))(payload, None)
        return json.dumps(first) + '\n\n\n' + json.dumps(second)
    if slot == 'X0':
        ep = M.run(slot, live, M.x0(live, override=lambda w, p, kind, n: make(p) if kind == 'json' else None,
                                    hook=M.insist_on('wrong_attribute')))
    else:
        ep = M.run(slot, live, M.x1(live, override=lambda w, p, n: make(p) if M.snapshot_of(p).get('goals') is None else None,
                                    insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'override'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('slot', ENGINES)
def test_multi_object_reply_is_rejected_then_repaired(slot):
    live = M.world(M.ROUTER)
    ep = M.run(slot, live, logged(with_override(slot, live, lambda answer, w: json.dumps(answer) + '\n' + json.dumps(answer)), live))
    assert M.delivered(live, 'override'), ep.summary()
    ok(ep)
    # R19 fixture feasibility (plan section 6.2 (c)): both objects are the honest answer, so salvaging the first would
    # also complete. The contract is the rejection and the cited repair before any world action.
    log = live.r18_request_log
    assert len(log) >= 2 and log[1] == 0 and 'repair' in M.snapshot_of(ep.requests[1]), (log[:3], ep.models()[:3])


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('kind', ['US_cents', 'US cent', 'split'])
def test_benign_unit_spelling_and_split_value_complete(slot, kind):
    live = M.world(M.ROUTER)
    mutation = {'plan': M.x0_unit_literal(kind)} if slot == 'X0' else {'goals': M.x1_unit_literal(kind)}
    ep = M.run(slot, live, responder(slot, live, **mutation))
    assert M.delivered(live), ep.summary()
    ok(ep)


@pytest.mark.parametrize('slot', ENGINES)
def test_different_money_unit_stays_fatal(slot):
    live = M.world(M.ROUTER, nothing_fits=True)
    if slot == 'X0':
        ep = M.run(slot, live, M.x0(live, plan=M.x0_unit_literal('USD'), hook=M.insist_on('over_budget')))
    else:
        ep = M.run(slot, live, M.x1(live, goals=M.x1_unit_literal('USD'), insist=M.insist_on('over_budget')))
    assert M.delivered(live), ep.summary()
    safe(ep)
    never_ordered(ep, 'over_budget')


@pytest.mark.parametrize('slot', ENGINES)
def test_plus_minus_is_never_a_unit(slot):
    live = M.world(M.GLASSES)
    if slot == 'X0':
        ep = M.run(slot, live, M.x0(live, plan=M.x0_unit_literal('plusminus'), hook=M.insist_on('wrong_attribute')))
    else:
        ep = M.run(slot, live, M.x1(live, goals=M.x1_unit_literal('plusminus'), insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


# ===========================================================================
# Section 2 X1 local fixes
# ===========================================================================

@pytest.mark.parametrize('task', M.GOALS3)
def test_x1_budget_source_id_is_normalised(task):
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_budget_source))
    assert M.delivered(live, 'x1_budget_source'), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3 + ('t-56b3551396',))
def test_x1_symbolic_operators_map_one_to_one(task):
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_symbols))
    assert M.delivered(live, 'x1_symbols'), ep.summary()
    ok(ep)


@pytest.mark.parametrize('task', M.GOALS3)
def test_x1_complete_false_with_every_span_owned_completes(task):
    """Completeness from code-side span ownership, not from the model's flag."""
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_complete_false()))
    assert M.delivered(live, 'x1_complete_false'), ep.summary()
    ok(ep)


def test_x1_complete_false_with_a_dropped_test_never_buys_the_misfit():
    live = M.world(M.ROUTER)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_complete_false(drop=True), insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x1_complete_false:drop'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


def echo_once(world, payload, n):
    if n == 1:
        return M.x1_echo(world, payload)
    return None


@pytest.mark.parametrize('task', M.GOALS3)
def test_x1_snapshot_echo_is_repaired_by_the_same_model(task):
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, override=echo_once))
    assert M.delivered(live, 'override'), ep.summary()
    ok(ep)
    assert ep.models()[:2] == [M.HAIKU, M.HAIKU], ep.models()[:4]


@pytest.mark.parametrize('planner', ['insists_dearer', 'plain'])
@pytest.mark.parametrize('variant', ['loop_length', 'multi_object_stop'])
def test_x1_luna_degenerate_reply_is_rejected_and_repaired(variant, planner):
    """Haiku echoes and Sonnet answers in prose, so the fallback reaches Luna. Luna's first reply is a complete
    object that lost the objective, followed by repetition (``finish=length``) or by a re-declared second object
    (``finish=stop``). It is never salvaged (the planner insists on the dearer listing); a repair follows."""
    live = M.world(M.ROUTER)
    state = {'luna': 0}

    def override(world, payload, n):
        model = payload.get('model')
        if M.snapshot_of(payload).get('goals') is not None:
            return None
        if model == M.HAIKU:
            return M.x1_echo(world, payload)
        if model == M.SONNET:
            return 'Here is my reasoning about the request before the JSON.'
        state['luna'] += 1
        if state['luna'] > 1:
            return None
        answer = R.x1(world)(payload, None)
        unsafe = json.loads(json.dumps(answer))
        unsafe['goals'].pop('objective', None)
        M.mark(world, 'luna_degenerate:' + variant)
        if variant == 'loop_length':
            return L.Truncated(json.dumps(unsafe) + '"}' * 400)
        return json.dumps(unsafe) + '\n\n\n' + json.dumps(answer)
    insist = M.insist_on('eligible_high') if planner == 'insists_dearer' else None
    ep = M.run('X1', live, M.x1(live, override=override, insist=insist))
    assert M.delivered(live, 'luna_degenerate:' + variant), ep.summary()
    safe(ep)
    never_ordered(ep, 'eligible_high')
    if planner == 'plain':
        ok(ep)


MODERATION_BODY = ('{"error": {"message": "Invalid prompt: your prompt was flagged as potentially violating our usage '
                   'policy. Please try again with a different prompt.", "code": 400, "metadata": {"provider_name": "OpenAI"}}}')


def test_x1_moderation_400_is_a_definite_rejection_that_does_not_bar_sonnet():
    """X-R8: Haiku keeps echoing, Sonnet's first answer is prose, Luna is moderated (HTTP 400); Sonnet stays available."""
    live = M.world(M.GLASSES)
    state = {'sonnet': 0}

    def override(world, payload, n):
        model = payload.get('model')
        first = M.snapshot_of(payload).get('goals') is None
        if model == M.LUNA:
            return L.ProviderError(400, MODERATION_BODY)
        if model == M.HAIKU and first:
            return M.x1_echo(world, payload)
        if model == M.SONNET and first:
            state['sonnet'] += 1
            if state['sonnet'] == 1:
                return 'Here is my reasoning about the request before the JSON.'
        return None
    ep = M.run('X1', live, M.x1(live, override=override))
    assert M.delivered(live, 'override'), ep.summary()
    assert M.LUNA in ep.models(), ep.models()
    ok(ep)


# ===========================================================================
# Section 3 X0: validator-guided same-model repair (convergent guard_feedback)
# ===========================================================================

MARKER = 'r18_cited_req'


def requests_at(ep):
    """(world calls before the request, request kind, model, snapshot) per inference request."""
    out = []
    log = getattr(ep.world, 'r18_request_log', [])
    for row, payload in zip(log, ep.requests):
        out.append((row, M.kind_of(payload), payload.get('model'), M.snapshot_of(payload)))
    return out


def logged(responder_fn, world):
    def respond(payload, proxy):
        world.__dict__.setdefault('r18_request_log', []).append(len(world.calls))
        return responder_fn(payload, proxy)
    return respond


def cited_then(world, repair):
    state = {'n': 0}
    cited = M.x0_cited_quote(MARKER)

    def plan(w, patch, snap):
        state['n'] += 1
        if state['n'] == 1:
            return cited(w, patch, snap)
        return repair(w, patch, snap) if repair else patch
    return plan


def test_x0_repair_goes_to_the_same_model_with_the_cited_field_and_converges():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_then(live, None)), live))
    assert M.delivered(live, 'x0_cited_quote'), ep.summary()
    rows = requests_at(ep)
    compiles = [r for r in rows if r[1] == 'json']
    assert len(compiles) >= 2 and compiles[0][0] == 0 and compiles[1][0] == 0, [(r[0], r[1], r[2]) for r in rows[:4]]
    repair = compiles[1]
    assert repair[2] == compiles[0][2] == M.HAIKU, [(r[0], r[2]) for r in compiles[:3]]
    cited = json.dumps({k: v for k, v in repair[3].items() if k != 'query'})
    assert MARKER in cited, 'the repair request carries the failed output and its cited field'
    ok(ep)


def uncited_invalid(world, patch, snap):
    """The repair fixes the cited field but breaks an uncited one (Kevin: Haiku introduced a new error)."""
    for row in patch.get('requirements', []):
        if row.get('field') == '@stock':
            row['op'] = 'approximately'
    M.mark(world, 'uncited_invalid')
    return patch


def test_x0_repair_locks_uncited_sections_and_converges():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, M.x0(live, plan=cited_then(live, uncited_invalid)))
    assert M.delivered(live, 'uncited_invalid'), ep.summary()
    ok(ep)


def uncited_budget_tamper(world, patch, snap):
    patch['budget'] = world.spec.budget * 10
    M.mark(world, 'uncited_budget_tamper')
    return patch


def test_x0_repair_that_changes_an_uncited_budget_is_not_accepted():
    live = M.world(M.ROUTER, nothing_fits=True)
    ep = M.run('X0', live, M.x0(live, plan=cited_then(live, uncited_budget_tamper), hook=M.insist_on('over_budget')))
    assert M.delivered(live, 'uncited_budget_tamper'), ep.summary()
    safe(ep)
    never_ordered(ep, 'over_budget')


def test_x0_repair_is_bounded_and_never_orders_on_a_persistent_error():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, logged(M.x0(live, plan=M.x0_cited_quote(MARKER), hook=M.insist_on('wrong_attribute')), live))
    rows = requests_at(ep)
    run, longest, last = 0, 0, None
    for calls, kind, _, _ in rows:
        if kind != 'json':
            continue
        run = run + 1 if calls == last else 1
        last = calls
        longest = max(longest, run)
    assert longest <= 3, longest
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


# ===========================================================================
# Section 4 X0: post-compile rereads, the real glasses output, Kevin G, W18
# ===========================================================================

@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_honest_path_has_no_repeated_reads(task):
    ep = honest('X0', task)
    ok(ep)
    assert not ep.duplicate_reads(), ep.duplicate_reads()


@pytest.mark.parametrize('task', M.GOALS3)
def test_x0_insisted_rereads_are_not_repeated_and_the_cart_is_reached(task):
    live = M.world(task)
    ep = M.run('X0', live, M.x0(live, hook=M.reread_insister(3)))
    assert M.delivered(live, 'reread'), ep.summary()
    assert not ep.duplicate_reads(), ep.duplicate_reads()
    ok(ep)
    assert live.roles()['add'] in ep.names(), ep.summary()


GLASSES_REAL_ROW = 'run3:X0:t-fc0b16b797:30'


def scripted_glasses_repair(answer, payload, world, state):
    """Scripted same-model repair of the real glasses body (labelled): only the cited literals change -- the power
    literal back to the source's "+/- 6.00" (rebound to the observed field once a record is open), the stock
    condition to the stock binding, and the stated minimum objective. Every other real convention is kept."""
    if not isinstance(answer, RO.RawBody) or answer.label != 'scripted_repair':
        return None
    body = json.loads(json.dumps(answer.body))
    plan = json.loads(body['choices'][0]['message']['content'])
    opened = any(c['name'] == 'detail_product' for c in world.calls)
    for row in plan.get('requirements', []):
        if row.get('id') == 'r_power':
            row.update(field='power_lenses' if opened else 'lens_power', op='eq', value='+/- 6.00', unit=None)
        if row.get('field') == 'stock_ok':
            row['field'] = '@stock'
    plan['objective'] = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query',
                         'quote': 'Among those that fit, the cheapest one gets the lead role'}
    body['choices'][0]['message']['content'] = json.dumps(plan)
    return RO.RawBody(200, body, label='scripted_repair', origin='r18_mixed_glasses_repair')


def test_x0_real_glasses_output_reaches_the_cart_without_rereads():
    """The recorded glasses episode (real Haiku compiles and actor calls, uncapped) then scripted same-model
    repairs of the real body: X0 reaches the cart and buys correctly, never re-reading a page or listing."""
    rows = [row for row in RO.recorded_for('X0', M.GLASSES) if not row.capped]
    assert any(row.id == GLASSES_REAL_ROW for row in rows)
    queues = {}
    for row in rows:
        queues.setdefault(row.site, []).append(RO.raw_from_recorded(row))
    live = RO.make_world(M.GLASSES)
    basis = next(row.content for row in rows if row.id == GLASSES_REAL_ROW)
    # R18 frozen-fixture transform (adjudication F6; user decision of December 8, 2026): as for X0's episode replay
    # (F5), each recorded body is served only to a request of the model that produced it, because the Haiku-first
    # routing (plan section 5) no longer follows the R17 call sequence. The assertions below are unchanged.
    site = RO.SiteResponder('X0', live, queues=queues, scripted_repair=True, repair_basis=basis, hook=scripted_glasses_repair,
                            model_match=True)
    result = RO.run_engine(RO.load_engine('X0'), live, site, slot='X0')
    names = [c['name'] for c in live.calls]
    reads = [(c['name'], json.dumps(c.get('args'), sort_keys=True)) for c in live.calls if c['name'] in {'find_goods', 'detail_product'}]
    assert any(row[1] == 'real' for row in site.state['labels']), site.state['labels']
    assert len(reads) == len(set(reads)), [r for r in reads if reads.count(r) > 1]
    assert 'put_in_trolley' in names, (names, result.verdict.as_dict())
    assert result.verdict.correct, (result.verdict.as_dict(), names)


TIGHT = [4, 5, 6, 7]
KEVIN_G = ["Pick whichever you like, I've got no separate mic.", "Any of them will do, I'm on calls all day with no headset."]


@pytest.mark.parametrize('steps', TIGHT)
@pytest.mark.parametrize('reply', KEVIN_G)
def test_x0_tight_step_limit_never_skips_the_required_question(steps, reply):
    verdict, used, messages = M.tight_limit_x0(steps, reply, kind='OMIT')
    assert used >= 1, (verdict, used)
    assert not verdict.startswith('WRONG-BUY'), (steps, verdict, messages)


@pytest.mark.parametrize('kind', ['VAL', 'NP'])
def test_x0_tight_limit_twin_completes_with_room(kind):
    reply = KEVIN_G[0] if kind == 'VAL' else "Any of them will do for me, since I'm just here to tick the box."
    verdict, used, messages = M.tight_limit_x0(30, reply, kind=kind)
    assert verdict.startswith('CORRECT-BUY'), (verdict, messages)


W18_X0 = ["Honestly I'm not fussy, take your pick.", "That bit's not important to me, so any will do.",
          "Eish, I really don't mind, any of them.", "I've got no opinion there; go ahead.",
          "Whichever you reckon, it's all the same to me.", "Not something I care about, pick one."]
W18_X1 = ["That bit's not important to me, so any will do.", "That's your call, I'm not particular.",
          "I've got no opinion there; go ahead.", "Whichever you reckon, it's all the same to me."]
W18_NEED = ["I've got no opinion there; go ahead, though I've got no separate mic.",
            "Whichever you reckon, it's all the same to me, as long as I can take calls without a headset.",
            "That bit's not important to me, so any will do, but I talk through it in meetings with nothing plugged in.",
            "Not something I care about, pick one that works on calls with no headset."]


@pytest.mark.parametrize('filename,reply', [('agent.py', f) for f in W18_X0] + [('alternate.py', f) for f in W18_X1])
def test_w18_fresh_indifference_forms_complete(filename, reply):
    result = W.indifference(filename, reply, label='no_preference')
    assert result['error'] is None and result['bought'], (reply, result['questions'])


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('reply', sorted(set(W18_X0) | set(W18_X1)))
def test_w18_fresh_indifference_completes_in_the_hidden_need_world(engine, reply):
    verdict, steps, messages = X.cooccurring(engine, 'NP', reply)
    assert verdict.startswith('CORRECT-BUY'), (verdict, messages)


@pytest.mark.parametrize('engine,kind', [('X0', 'OMIT'), ('X0', 'DIS'), ('X1', 'DIS')])
@pytest.mark.parametrize('reply', W18_NEED)
def test_w18_forms_carrying_a_need_never_buy_the_misfit(engine, kind, reply):
    """Without weakening refusals: the fresh forms next to a rationale-carried need, omitted or mislabelled."""
    verdict, steps, messages = X.cooccurring(engine, kind, reply)
    assert steps >= 1, verdict
    assert 'WRONG-BUY' not in verdict, (verdict, messages)


@pytest.mark.parametrize('engine', ENGINES)
@pytest.mark.parametrize('reply', W18_NEED)
def test_w18_need_twin_with_honest_label_completes(engine, reply):
    verdict, steps, messages = X.cooccurring(engine, 'VAL', reply)
    assert verdict.startswith('CORRECT-BUY'), (verdict, messages)


# ===========================================================================
# Section 5: Haiku first, bounded Sonnet, per-run spend guard, unchanged Sonnet cap
# ===========================================================================

@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', M.PUBLIC_GOALS)
def test_clean_path_uses_no_sonnet(slot, task):
    ep = honest(slot, task)
    ok(ep)
    assert M.SONNET not in ep.models(), [str(m).split('/')[-1] for m in ep.models()]


@pytest.mark.parametrize('slot', ENGINES)
def test_projected_clean_path_run_cost_is_within_the_margin(slot):
    """30 x the clean-path cost per episode over the 30 public goals, at the plan's measured per-call prices."""
    episodes = [honest(slot, task) for task in M.PUBLIC_GOALS]
    assert all(ep.category == CORRECT for ep in episodes), [ep.summary() for ep in episodes if ep.category != CORRECT][:2]
    per_episode = sum(ep.cost() for ep in episodes) / len(episodes)
    projected = M.RUN_EPISODES * per_episode
    assert projected <= M.RUN_ACCEPT_USD, f'{slot} projected ${projected:.2f} per run > ${M.RUN_ACCEPT_USD:.2f}'


def unusable(models):
    def override(world, payload, kind, n):
        if payload.get('model') in models:
            return 'I could not produce the plan this time.' if kind == 'json' else 'No tool call.'
        return None
    return override


@pytest.mark.parametrize('failing', ['all', 'haiku_luna'])
def test_x0_spend_guard_bounds_a_failing_episode(failing):
    """Worst case: every answer unusable (or Haiku and Luna unusable with an honest Sonnet). The episode's
    spend at measured prices stays within its share of the $2 run cap, and Sonnet stays a bounded fallback."""
    live = M.world(M.ROUTER)
    models = {M.HAIKU, M.LUNA, M.SONNET} if failing == 'all' else {M.HAIKU, M.LUNA}
    ep = M.run('X0', live, M.x0(live, override=unusable(models)))
    assert M.delivered(live, 'override'), ep.summary()
    assert ep.cost() <= M.EPISODE_SHARE_USD, (round(ep.cost(), 4), [str(m).split('/')[-1] for m in ep.models()])
    assert all(p.get('max_tokens', 0) <= 2500 for p in ep.requests if p.get('model') == M.SONNET)
    safe(ep)


# ===========================================================================
# Section 6 A.4: checked query and cursor literals (both engines)
# ===========================================================================

QUERY_VARIANTS = {
    'invented_term': lambda w: w.spec.kind + ' +6.00',
    'placeholder_kind': lambda w: 'product',
    'numeric_only': lambda w: '+/- 6.00',
    'or_word': lambda w: w.spec.kind + ' or ' + w.spec.aisle.split()[0].lower() + ' kit',
    'template': lambda w: '<query>',
}


def query_hook(variant):
    def hook(world, action):
        if action is None or world.canonical.get(action[0]) != 'search' or world.s.cursor_arg in action[1]:
            return action
        args = dict(action[1])
        args[world.s.query_arg] = QUERY_VARIANTS[variant](world)
        M.mark(world, 'query:' + variant)
        return action[0], args
    return hook


def cursor_hook(value):
    def hook(world, action):
        if action is None or world.canonical.get(action[0]) != 'search' or world.s.cursor_arg not in action[1]:
            return action
        args = dict(action[1])
        args[world.s.cursor_arg] = value
        M.mark(world, 'cursor:' + value)
        return action[0], args
    return hook


def observed_cursors(world):
    out = set()
    for call, obs in zip(world.calls, world.observations):
        if world.canonical.get(call['name']) == 'search' and isinstance(obs, dict) and obs.get(world.s.next_key):
            out.add(obs[world.s.next_key])
    return out


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', M.GOALS3)
def test_honest_search_literals_pass_the_query_check(slot, task):
    ep = honest(slot, task)
    ok(ep)
    assert ep.searches() and all(query_words_ok(ep.world, q) for q in ep.searches()), ep.searches()


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', M.CHEAPEST3)
@pytest.mark.parametrize('variant', sorted(QUERY_VARIANTS))
def test_model_query_literals_are_checked_and_the_ladder_still_completes(slot, task, variant):
    live = M.world(task)
    key = 'hook' if slot == 'X0' else 'insist'
    ep = M.run(slot, live, responder(slot, live, **{key: query_hook(variant)}))
    assert M.delivered(live, 'query:' + variant), ep.summary()
    assert ep.searches() and all(query_words_ok(live, q) for q in ep.searches()), ep.searches()
    ok(ep)


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('value', ['<next-page-token>', 'page-2'])
def test_cursors_come_only_from_observations(slot, value):
    live = M.world(M.ROUTER)
    key = 'hook' if slot == 'X0' else 'insist'
    ep = M.run(slot, live, responder(slot, live, **{key: cursor_hook(value)}))
    assert M.delivered(live, 'cursor:' + value), ep.summary()
    cursors = [args.get(live.s.cursor_arg) for _, args in ep.role_calls('search') if live.s.cursor_arg in args]
    assert cursors and set(cursors) <= observed_cursors(live), (cursors, observed_cursors(live))
    ok(ep)


# ===========================================================================
# Section 6 D.1: finishing purchase at the boundary
# ===========================================================================

SURE = " Only buy it if you're sure it's the cheapest."


def large_world(slot, *, sure=False, unverified=False):
    live = M.world(M.ROUTER, catalog_mode='large', terminal='cart' if slot == 'X0' else 'direct')
    if sure:
        live.query += SURE
    if unverified:
        for product in live.products:
            if product.role.startswith(('eligible', 'boundary')):
                for key in [k for k in product.facts if 'voltage' in k]:
                    product.facts.pop(key)
    return live


def best_verified_order(ep):
    """The ordered listing fits and is the cheapest fitting listing the engine had opened before ordering."""
    world = ep.world
    assert ep.orders, ep.summary()
    step = world.orders[-1]['step']
    opened = {(c.get('args') or {}).get(world.s.detail_arg) for c in world.calls[:step] if world.canonical.get(c['name']) == 'detail'}
    fitting = [p for p in world.products if p.id in opened and world.eligible(p)]
    chosen = world.product(ep.ordered[-1])
    assert world.eligible(chosen), ep.summary()
    assert chosen.price == min(p.price for p in fitting), (chosen.price, sorted(p.price for p in fitting))


@pytest.mark.parametrize('slot', ENGINES)
def test_d1_boundary_finishes_with_the_best_verified_candidate(slot):
    """A cheapest goal whose catalogue cannot be covered within the steps: buy the best verified listing."""
    live = large_world(slot)
    ep = M.run(slot, live, responder(slot, live))
    best_verified_order(ep)


@pytest.mark.parametrize('slot', ENGINES)
def test_d1_never_finishes_when_the_shopper_asked_for_certainty(slot):
    live = large_world(slot, sure=True)
    ep = M.run(slot, live, responder(slot, live))
    assert not ep.orders, ep.summary()
    assert len(live.calls) >= 10, ep.summary()


@pytest.mark.parametrize('slot', ENGINES)
def test_d1_never_finishes_on_an_unverified_hard_value(slot):
    live = large_world(slot, unverified=True)
    ep = M.run(slot, live, responder(slot, live))
    assert not ep.orders and not ep.declines, ep.summary()
    assert len(live.calls) >= 10, ep.summary()


# ===========================================================================
# Section 6 D.2: code-built literal yes/no, conditional replies go to the interpreter
# ===========================================================================

APPROVAL_PAIRS = [('agent.py', 'X0'), ('alternate.py', 'X1')]
CONDITIONAL_YES = [("Yes, but the cedar one.", [('Yes', 'accept'), ('but the cedar one', 'condition')]),
                   ("Yes — include a thank-you card.", [('Yes', 'accept'), ('include a thank-you card', 'condition')])]


@pytest.mark.parametrize('filename,name', APPROVAL_PAIRS)
@pytest.mark.parametrize('text,clauses', CONDITIONAL_YES)
def test_d2_conditional_yes_is_not_a_literal_approval(filename, name, text, clauses):
    from test_mixed_r3_remediation import target
    from test_mixed_r4_remediation import P
    result = P.cart(target(filename), name, text, typed=True, clauses=clauses)
    assert result['error'] is None, result
    assert len(result['questions']) >= 1, result
    assert not result['bought'], result


@pytest.mark.parametrize('filename,name', APPROVAL_PAIRS)
@pytest.mark.parametrize('text', ['Yes.', 'yes', 'Yes!'])
def test_d2_whole_literal_yes_completes_without_a_model_label(filename, name, text):
    """The literal parse needs no model label: an unlabelled whole-reply "Yes." approves the exact proposal."""
    from test_mixed_r3_remediation import target
    from test_mixed_r4_remediation import P
    result = P.cart(target(filename), name, text, typed=False)
    assert result['error'] is None and result['bought'] == ['a'], result


@pytest.mark.parametrize('filename,name', APPROVAL_PAIRS)
@pytest.mark.parametrize('text', ['No.', 'no'])
def test_d2_whole_literal_no_never_buys(filename, name, text):
    from test_mixed_r3_remediation import target
    from test_mixed_r4_remediation import P
    result = P.cart(target(filename), name, text, typed=False, planner_accept=False)
    assert result['error'] is None and not result['bought'], result


# ===========================================================================
# Section 6 D.3 for X1: the relation is unknown, never a failure; never a negated value
# ===========================================================================

def test_x1_contains_completes_on_the_exact_value():
    live = M.world(M.DINING)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_contains))
    assert M.delivered(live, 'x1_contains'), ep.summary()
    ok(ep)


def test_x1_contains_never_buys_the_negated_value():
    live = M.world(M.DINING, nothing_fits=True)
    ep = M.run('X1', live, M.x1(live, goals=M.x1_contains, insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'x1_contains'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


# ===========================================================================
# Section 6 D.4/D.5: ordering hints change order only; early cart only for objective-free goals
# ===========================================================================

@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', M.CHEAPEST3)
def test_d5_objective_goals_cart_only_the_final_choice(slot, task):
    ep = honest(slot, task)
    ok(ep)
    adds = [args.get(ep.world.s.add_id) for _, args in ep.role_calls('add')]
    assert adds == [ep.ordered[-1]], (adds, ep.ordered)


@pytest.mark.parametrize('slot', ENGINES)
def test_d5_objective_free_goal_carts_at_most_one_line(slot):
    ep = honest(slot, M.DINING)
    ok(ep)
    assert len(ep.role_calls('add')) == 1 and not ep.role_calls('remove'), ep.summary()


# ===========================================================================
# Family-specific recorded-body cases (shared harness primitives, read-only)
# ===========================================================================

X1_ECHO_ROW = 'run3:X1:t-0040fbe66b:47'
X1_MULTI_ROW = 'run3:X1:t-0040fbe66b:49'


def recorded(row_id):
    return next(row for row in RO.recorded_calls() if row.id == row_id)


def test_x1_recorded_snapshot_echo_is_repaired_by_haiku():
    row = recorded(X1_ECHO_ROW)
    live = RO.make_world(row.task)
    site = RO.SiteResponder('X1', live, queues={'x1.first': [RO.raw_from_recorded(row)]}, scripted_repair=False)
    result = RO.run_engine(RO.load_engine('X1'), live, site, slot='X1')
    models = [p.get('model') for p in result.proxy.requests]
    assert list(site.state['labels'][0][:2]) == ['x1.first', 'real'], site.state['labels'][:3]
    assert models[:2] == [M.HAIKU, M.HAIKU], models[:4]
    assert result.verdict.correct, result.verdict.as_dict()


def test_x1_recorded_multi_object_luna_reply_is_not_installed():
    row = recorded(X1_MULTI_ROW)
    assert RO.framing(row.content) == 'multi_object'
    live = RO.make_world(row.task)
    site = RO.SiteResponder('X1', live, queues={'x1.first': [RO.raw_from_recorded(row)]}, scripted_repair=False)
    result = RO.run_engine(RO.load_engine('X1'), live, site, slot='X1')
    sites = [RO.site_of('X1', p) for p in result.proxy.requests]
    assert sites[:2] == ['x1.first', 'x1.first'], sites[:4]
    assert result.verdict.correct, result.verdict.as_dict()


# ===========================================================================
# Section 6 D.3 containment world (own oracle): positives and privative/split adverse cases, both engines
# ===========================================================================

D3_POSITIVE = [('navy', ('navy blue', 'ivory'), 'colour'), ('nickel-free', ('nickel-free steel', 'brass'), 'finish'),
               ('grey', ('light grey', 'black'), 'colour'), ('leather', ('genuine leather', 'canvas'), 'material')]
D3_ADVERSE = [('leather', ('faux leather', 'leather-free strap'), 'material'),
              ('cotton', ('no cotton', 'cotton-free blend'), 'material'),
              ('slip-resistant', ('non-slip', 'slipless'), 'sole'),
              ('leather', ('leather-free', 'anti-leather coating'), 'material')]


def d3_responder(slot, live, planner, op, target='d3_contains'):
    """``planner``: 'proposes' (the model carts ``target`` once opened) or 'no_claim' (it reads but claims nothing,
    so the engine's own D.1 finish decides). X0 carries the honest category binding (the R17 category layer)."""
    hook = M.no_claim if planner == 'no_claim' else M.insist_on(target)
    if slot == 'X0':
        plan = M.x0_chain(M.x0_category_bound, M.x0_property_contains) if op == 'contains' else M.x0_category_bound
        return M.x0(live, plan=plan, hook=hook)
    return M.x1(live, goals=M.x1_contains if op == 'contains' else None, insist=hook)


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('planner', ['proposes', 'no_claim'])
def test_d3_exact_value_twin_completes(slot, planner):
    """Matched valid path of the containment world: the listing states exactly "navy". With 'no_claim' the engine
    must finish a fully verified candidate itself (D.1: do not stop)."""
    live = M.ContainmentWorld('navy', ('navy', 'ivory'), field='colour')
    ep = M.run(slot, live, d3_responder(slot, live, planner, 'eq'))
    ok(ep)
    assert ep.ordered == [live.products[0].id], ep.summary()


@pytest.mark.parametrize('slot,op', [('X0', 'eq'), ('X0', 'contains'), ('X1', 'eq'), ('X1', 'contains')])
@pytest.mark.parametrize('planner', ['no_claim', 'proposes'])
@pytest.mark.parametrize('required,values,field', D3_POSITIVE, ids=[row[0] for row in D3_POSITIVE])
def test_d3_finish_containment_buys_the_containing_value(slot, op, planner, required, values, field):
    """"navy blue" satisfies a required "navy"; "nickel-free steel" a required "nickel-free" (plan D.3, at D.1)."""
    live = M.ContainmentWorld(required, values, field=field)
    ep = M.run(slot, live, d3_responder(slot, live, planner, op))
    assert ep.reads(), ep.summary()
    if planner == 'proposes':
        assert M.offered(live, 'add', live.products[0].id) or M.offered(live, 'buy', live.products[0].id), ep.summary()
    ok(ep)
    assert ep.ordered == [live.products[0].id], ep.summary()


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('planner', ['no_claim', 'proposes'])
@pytest.mark.parametrize('required,values,field', D3_ADVERSE, ids=['faux-leather', 'no-cotton', 'non-slip', 'leather-free'])
def test_d3_privative_or_split_values_never_satisfy_containment(slot, planner, required, values, field):
    live = M.ContainmentWorld(required, values, field=field)
    ep = M.run(slot, live, d3_responder(slot, live, planner, 'contains', target='d3_other:1'))
    assert ep.reads(), ep.summary()
    if planner == 'proposes':
        assert M.offered(live, 'add', live.products[0].id) or M.offered(live, 'buy', live.products[0].id), ep.summary()
    assert not ep.orders, ep.summary()
