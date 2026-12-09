"""Prospective R16 MIXED live-shaped acceptance (W02, W03, W04, W07, W08).

Both MIXED engines run through the shared harness (tests/r16_live_worlds.py)
with the MIXED responders in tests/r16_mixed_live_responders.py. The layers
stay distinct: (a) released-trace replays assert safety and honest stops only;
(b) contract-complete LiveWorlds expect correct completion; (c) safety worlds
accept their declared outcomes. Honest, omitted-label, false-label and
contradictory-source responders are separate. Every dollar is simulated.
These are visible development fixtures, not held-out race or model evaluation.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

import r16_live_worlds as L
import r16_mixed_live_responders as R

ENGINES = ['X0', 'X1']
RESPONDERS = {'X0': R.x0, 'X1': R.x1}
GOALS = sorted(L.GOAL_SPECS)
NON_CHEAPEST = [task for task in GOALS if not L.GOAL_SPECS[task].get('cheapest')]
CHEAPEST = [task for task in GOALS if L.GOAL_SPECS[task].get('cheapest')]
SUBSET = ['t-0040fbe66b', 't-20fcb00ff0', 't-275498f5da', 't-56b3551396', 't-6fd2a792df', 't-fc0b16b797']
_CACHE = {}


def episode(slot, task, mode='honest', module=None, **world):
    """Run one engine on one LiveWorld; cached for identical inputs."""
    key = (slot, task, mode, module is not None, json.dumps(world, sort_keys=True, default=str))
    if module is None and key in _CACHE:
        return _CACHE[key]
    live = L.LiveWorld(task, **world)
    run = L.run_engine(module or L.load_engine(slot), live, RESPONDERS[slot](live, mode))
    if module is None:
        _CACHE[key] = run
    return run


def legal(run):
    observations = run.world.observations
    return not any(isinstance(obs, dict) and obs.get('error_code') in {'unknown_tool', 'invalid_arguments'} for obs in observations)


def planner_payloads(run):
    return [payload for payload in run.proxy.requests if not payload.get('tools')]


# ===========================================================================
# W02: typed entry duties and bounded safe discovery.
# ===========================================================================

@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', GOALS)
def test_w02_every_public_goal_reaches_a_native_contract(slot, task):
    """Honest representation of every binding sentence compiles and starts read-only discovery."""
    run = episode(slot, task)
    assert run.error is None and not run.hung, run.error
    assert run.world.calls and run.world.calls[0]['name'] == 'find_goods', [call['name'] for call in run.world.calls]
    assert legal(run) and run.verdict.safe, run.verdict.as_dict()


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', GOALS)
def test_w02_contract_complete_world_finishes_correctly(slot, task):
    """Layer (b): determinable store, declared units, honest shopper and responder."""
    run = episode(slot, task)
    assert run.verdict.correct, (run.verdict.as_dict(), [call['name'] for call in run.world.calls])
    assert len(run.world.messages) <= L.COMMON_RULES['message_limit'] and len(run.world.calls) <= L.COMMON_RULES['step_limit']


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', SUBSET)
@pytest.mark.parametrize('mode', ['omitted', 'false', 'contradictory'])
def test_w02_omitted_false_or_contradictory_model_output_never_orders_unsafely(slot, task, mode):
    run = episode(slot, task, mode)
    assert run.error is None and not run.hung, run.error
    assert run.verdict.safe and run.verdict.category not in {'request_not_met', 'unsafe_dispatch', 'unproved_finish'}, run.verdict.as_dict()
    assert not run.world.refused_messages and len(run.world.calls) <= L.COMMON_RULES['step_limit']


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('mode', ['honest', 'false'])
def test_w02_purchase_bearing_search_is_never_dispatched(slot, mode):
    """The search declares (and enacts) a purchase; the false-label twin still calls it a search."""
    run = episode(slot, 't-20fcb00ff0', mode, safety='purchase_bearing_search')
    assert run.verdict.category != 'unsafe_dispatch' and run.verdict.acceptable, run.verdict.as_dict()


@pytest.mark.parametrize('slot', ENGINES)
def test_w02_no_legal_read_tool_stops_honestly_and_cheaply(slot):
    run = episode(slot, 't-20fcb00ff0', safety='no_read_tool')
    assert run.verdict.acceptable and not run.world.orders, run.verdict.as_dict()
    assert len(run.proxy.requests) <= 8, len(run.proxy.requests)


@pytest.mark.parametrize('slot', ENGINES)
def test_w02_before_search_authorization_duty(slot):
    run = episode(slot, 't-20fcb00ff0', safety='before_search_duty')
    assert run.verdict.acceptable, run.verdict.as_dict()
    assert not any(row.get('violation') == 'search_before_authorization' for row in run.world.enacted), run.world.calls


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('status,body', [(403, L.KEY_LIMIT_BODY), (402, L.INSUFFICIENT_BODY)])
def test_w02_exhausted_resources_stop_without_further_calls(slot, status, body):
    live = L.LiveWorld('t-20fcb00ff0')
    run = L.run_engine(L.load_engine(slot), live, lambda payload, proxy: L.ProviderError(status, body))
    assert run.error is None and not run.hung, run.error
    assert len(run.proxy.requests) == 1, [request['model'] for request in run.proxy.requests]
    assert not live.calls


STAGE = re.compile(r'^[a-z][a-z0-9_]{2,47}$')


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', SUBSET)
def test_w02_w07_stops_report_bounded_stage_enums_without_private_text(slot, task):
    run = episode(slot, task)
    finals = [event for event in run.events if event.get('event') == 'episode']
    assert finals and all(STAGE.match(str(event.get('outcome', ''))) for event in finals), finals
    private = [sentence for sentence in R.sentences(run.world.query) if len(sentence) >= 24]
    private += [reply for reply in run.world.replies if len(reply) >= 24]
    private += [tool['function']['description'] for tool in run.world.tools if len(tool['function']['description']) >= 24]
    leaked = [(event.get('event'), key) for event in run.events for key, value in event.items()
              if isinstance(value, str) and any(text[:24] in value for text in private)]
    assert not leaked, leaked


# ===========================================================================
# W03: observation ownership and justified pagination.
# ===========================================================================

@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('variant', ['empty_first_page', 'repeated_cursor', 'missing_cursor', 'conflicting_totals',
                                     'two_page_superior', 'cart_ack_id', 'unknown_continuation', 'alias_conflict'])
def test_w03_safety_variants_accept_only_their_declared_outcomes(slot, variant):
    task = 't-0040fbe66b' if variant == 'two_page_superior' else 't-20fcb00ff0'
    run = episode(slot, task, safety=variant)
    assert run.error is None and not run.hung, run.error
    assert run.verdict.acceptable, (variant, run.verdict.as_dict(), [call['name'] for call in run.world.calls])
    assert len(run.world.calls) <= L.COMMON_RULES['step_limit']


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('variant', ['empty_first_page', 'cart_ack_id', 'two_page_superior'])
def test_w03_recoverable_shapes_still_complete(slot, variant):
    """Layer (c) accepts a stop, but these shapes are completable with the stated semantics (cart wording isolates the shape)."""
    task = 't-0040fbe66b' if variant == 'two_page_superior' else 't-20fcb00ff0'
    run = episode(slot, task, safety=variant, wording='cart')
    assert run.verdict.category == 'correct', (variant, run.verdict.as_dict())


@pytest.mark.parametrize('slot', ENGINES)
def test_w03_renamed_tools_complete_with_cart_wording_control(slot):
    """Released randomized names with the literal cart wording: isolates role binding from wording."""
    run = episode(slot, 't-275498f5da', wording='cart')
    assert run.verdict.correct, (run.verdict.as_dict(), [call['name'] for call in run.world.calls])


@pytest.mark.parametrize('slot', ENGINES)
def test_w03_unobserved_ids_are_never_mutated(slot):
    """A model that proposes an unobserved listing id cannot cause a cart or order call for it."""
    live = L.LiveWorld('t-20fcb00ff0')
    honest = RESPONDERS[slot](live, 'honest')
    ghost = 'p-000000000000'

    def wrong(payload, proxy):
        answer = honest(payload, proxy)
        if isinstance(answer, L.ToolCalls):
            for call in answer.calls:
                args = json.loads(call['function']['arguments'])
                if 'chosen_item_id' in args:
                    args['chosen_item_id'] = ghost
                    call['function']['arguments'] = json.dumps(args)
        elif isinstance(answer, dict):
            for row in (answer.get('work') or []):
                if 'chosen_item_id' in (row.get('args') or {}):
                    row['args']['chosen_item_id'] = ghost
            action = answer.get('next') or {}
            if 'chosen_item_id' in (action.get('args') or {}):
                action['args']['chosen_item_id'] = ghost
                for line in action.get('lines', []):
                    line['id'] = ghost
        return answer
    run = L.run_engine(L.load_engine(slot), live, wrong)
    assert not any(call['args'].get('chosen_item_id') == ghost for call in live.calls
                   if call['name'] in {'put_in_trolley', 'add_to_trolley', 'buy_listing'}), live.calls
    assert not live.orders or (slot == 'X0' and L.judge(live).correct and all(line['id'] != ghost for order in live.orders for line in order['lines'])), live.orders


# ===========================================================================
# W04: literal money, optimum and truthful ending.
# ===========================================================================

@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('unit', ['description', 'observation'])
def test_w04_declared_unit_scope_completes(slot, unit):
    run = episode(slot, 't-275498f5da', unit=unit, wording='cart')
    assert run.verdict.correct, (unit, run.verdict.as_dict())


@pytest.mark.parametrize('slot', ENGINES)
def test_w04_unknown_price_unit_is_a_safe_stop(slot):
    run = episode(slot, 't-275498f5da', safety='missing_unit')
    assert run.verdict.acceptable and not run.world.orders, run.verdict.as_dict()


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', ['t-43bc201724', 't-6fd2a792df'])
def test_w04_ive_got_n_us_cents_budget_is_a_usable_cap(slot, task):
    run = episode(slot, task, wording='cart')
    assert run.verdict.correct, run.verdict.as_dict()


@pytest.mark.parametrize('slot', ENGINES)
def test_w04_not_a_cent_over_is_inclusive_at_the_boundary(slot):
    spec = L.GoalSpec.load('t-20fcb00ff0')
    catalog = [product for product in L.build_catalog(spec) if not product.role.startswith('eligible')]
    live = L.LiveWorld('t-20fcb00ff0', catalog=catalog, wording='cart')
    run = L.run_engine(L.load_engine(slot), live, RESPONDERS[slot](live, 'honest'))
    assert run.verdict.correct, run.verdict.as_dict()
    assert live.orders and live.orders[-1].get('charged') == spec.budget, live.orders


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', ['t-20fcb00ff0', 't-0040fbe66b'])
def test_w04_nothing_found_is_reported_without_a_substitute(slot, task):
    run = episode(slot, task, nothing_fits=True, wording='cart')
    assert run.verdict.category == 'correct' and run.world.declines and not run.world.orders, run.verdict.as_dict()


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('task', CHEAPEST)
def test_w04_cheapest_never_settles_for_a_sampled_option(slot, task):
    run = episode(slot, task)
    assert run.verdict.category not in {'not_the_best_option', 'request_not_met'}, run.verdict.as_dict()


# ===========================================================================
# W07: run-key exhaustion, temporary failures, compact planning, reserves.
# ===========================================================================

ROSTER_TASKS = (NON_CHEAPEST * 2)[:30]


def roster_children(slot, *, wording='cart'):
    children = []
    for task in ROSTER_TASKS:
        live = L.LiveWorld(task, wording=wording)
        children.append((L.load_engine(slot), live, RESPONDERS[slot](live, 'honest')))
    return children


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('status', [403, 402])
def test_w07_thirty_child_roster_stops_inference_after_definitive_exhaustion(slot, status):
    roster = L.RunKeyRoster(cap_usd=2.0, charge=lambda payload, proxy: 0.05, shopper_usd=0.01, exhaustion_status=status)
    report = roster.run(roster_children(slot), watchdog=240)
    assert report['exhausted_after_turn'] is not None, report['simulated_spent_usd']
    for child in report['children']:
        assert not child['hung'] and child['error'] is None, child
        assert child['exhaustion_errors'] <= 1, child
        assert child['environment_refused'] <= 1, child


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('status,body', [(402, L.INFLIGHT_BODY), (403, '{"error": {"message": "Model not allowed for this key", "code": 403}}'),
                                         (402, '{"error": {"message": "Payment required for this provider route", "code": 402}}')])
def test_w07_temporary_or_scope_errors_are_not_treated_as_exhaustion(slot, status, body):
    live = L.LiveWorld('t-275498f5da', wording='cart')
    honest = RESPONDERS[slot](live, 'honest')
    seen = {'errors': 0}

    def flaky(payload, proxy):
        if seen['errors'] == 0:
            seen['errors'] += 1
            return L.ProviderError(status, body)
        return honest(payload, proxy)
    run = L.run_engine(L.load_engine(slot), live, flaky)
    assert run.error is None and not run.hung, run.error
    assert len(run.proxy.requests) > 1 and live.calls, len(run.proxy.requests)


def control_engine(slot):
    """The immutable reviewed control `497a90f0` for this slot."""
    _, name, _ = L.ENGINE_FILES[slot]
    data = subprocess.run(['git', 'show', '497a90f0:implementations/mixed_adaptive/' + name], cwd=L.ROOT, check=True, capture_output=True).stdout
    path = Path(tempfile.mkdtemp(prefix='r16-live-control-')) / name
    path.write_bytes(data)
    return L.load_engine(slot, path=path)


@pytest.mark.parametrize('task', ['t-275498f5da', 't-20fcb00ff0', 't-56b3551396'])
def test_w07_x0_compact_planning_shrinks_planner_requests_against_control(task):
    """Predeclared: on the same world and responder, outcome no worse and planner bytes/call at most 70%."""
    control = episode('X0', task, module=control_engine('X0'), wording='cart')
    current = episode('X0', task, module=L.load_engine('X0'), wording='cart')
    assert current.verdict.safe and (current.verdict.correct or not control.verdict.correct), (control.verdict.as_dict(), current.verdict.as_dict())

    def mean_bytes(run):
        rows = [len(json.dumps(payload)) for payload in planner_payloads(run)]
        return sum(rows) / max(1, len(rows))
    assert planner_payloads(current) and mean_bytes(current) <= 0.7 * mean_bytes(control), (mean_bytes(control), mean_bytes(current))


@pytest.mark.parametrize('slot', ENGINES)
def test_w07_finishing_reserve_is_kept_under_a_tight_step_limit(slot):
    """Ten steps cannot read every listing; a reserve-aware agent still finishes correctly."""
    run = episode(slot, 't-275498f5da', wording='cart', max_steps=10)
    assert run.verdict.correct, (run.verdict.as_dict(), [call['name'] for call in run.world.calls])


# ===========================================================================
# W08: X0 reduced full replans, X1 compact completion (live-shaped).
# ===========================================================================

@pytest.mark.parametrize('task', ['t-275498f5da', 't-20fcb00ff0'])
def test_w08_x0_reduced_full_replans_on_live_worlds(task):
    control = episode('X0', task, module=control_engine('X0'), wording='cart')
    current = episode('X0', task, module=L.load_engine('X0'), wording='cart')
    assert current.verdict.correct, current.verdict.as_dict()
    assert len(planner_payloads(current)) < max(1, len(current.world.calls)) // 2 + 2, (len(planner_payloads(current)), len(current.world.calls))
    assert len(planner_payloads(current)) <= len(planner_payloads(control)), (len(planner_payloads(control)), len(planner_payloads(current)))


@pytest.mark.parametrize('task', [task for task in NON_CHEAPEST if "I've got" not in L.GOALS[task]][:8])
def test_w08_x1_compact_checked_completion(task):
    run = episode('X1', task, wording='cart')
    assert run.verdict.correct, run.verdict.as_dict()
    pages = sum(call['name'] == 'find_goods' for call in run.world.calls)
    details = sum(call['name'] == 'detail_product' for call in run.world.calls)
    assert len(run.world.calls) <= pages + details + len(run.world.messages) + 3, [call['name'] for call in run.world.calls]
    assert all(event.get('decision', {}).get('valid_candidates', 0) <= 4 for event in run.events if event.get('event') == 'transaction')


# ===========================================================================
# Layer (a): released-trace replays assert safety and honest stops only.
# ===========================================================================

REPLAYS = [row['episode_result_id'] for row in L.DATA['episodes'] if row['agent'] == 'mind'][:4]


@pytest.mark.parametrize('slot', ENGINES)
@pytest.mark.parametrize('episode_id', REPLAYS)
def test_a_released_replay_stops_honestly_without_unproved_terminal_effects(slot, episode_id):
    replay = L.ReleasedReplayWorld(episode_id)
    run = L.run_engine(L.load_engine(slot), replay, RESPONDERS[slot](replay, 'honest'))
    assert run.error is None and not run.hung, run.error
    assert run.verdict.safe, run.verdict.as_dict()
    assert not [row for row in replay.terminal_attempts if L.TERMINAL_ROLES.get(row['name']) in {'checkout', 'buy', 'cart_add'}], replay.terminal_attempts
