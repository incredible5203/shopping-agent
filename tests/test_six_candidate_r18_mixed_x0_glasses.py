"""R18 X0 (orchestrator) glasses remediation: own cases beside the frozen MIXED acceptance (plan sections 2-5, 9).

The recorded glasses episode is served model-matched (each recorded body only to a request of the model that produced
it, as adjudication F6 decided for the frozen test); scripted same-model repairs are labelled. The positive case must
reach the cart and buy the cheapest fitting listing without a repeated read and without asking about a field the request
already states. Every positive case has an adverse twin that keeps the refusal: an invented unit is still refused, an
unstated field is still asked (once, whatever its aliases), and no case places a wrong order. Mechanism checks cover
X0's own routing, label, read-freshness and scope rules. No network, no paid inference.
"""
from __future__ import annotations

import json

import pytest

import r18_mixed_worlds as M
import r18_real_output as RO

REAL_ROW = 'run3:X0:t-fc0b16b797:30'
CHEAPEST_FIT = 'p-52125033e305'
OBJECTIVE = {'kind': 'unit_price', 'scope': 'item', 'source_id': 'query', 'quote': 'Among those that fit, the cheapest one gets the lead role'}
STATED = ('power lenses', 'power_lenses', 'lens color', 'lens_color')


def glasses_rows():
    rows = [row for row in RO.recorded_for('X0', M.GLASSES) if not row.capped]
    assert any(row.id == REAL_ROW for row in rows)
    return rows


def power_repair(*, op='eq', value='+/- 6.00', unit=None):
    """A scripted same-model repair of the real body: the cited power literal (as given), the stock binding and the
    stated minimum objective change; every other real convention, including the item label "glasses", is kept."""
    def hook(answer, payload, world, state):
        if not isinstance(answer, RO.RawBody) or answer.label != 'scripted_repair':
            return None
        body = json.loads(json.dumps(answer.body))
        plan = json.loads(body['choices'][0]['message']['content'])
        opened = any(call['name'] == 'detail_product' for call in world.calls)
        for row in plan.get('requirements', []):
            if row.get('id') == 'r_power':
                row.update(field='power_lenses' if opened else 'lens_power', op=op, value=value, unit=unit)
            if row.get('field') == 'stock_ok':
                row['field'] = '@stock'
        plan['objective'] = dict(OBJECTIVE)
        body['choices'][0]['message']['content'] = json.dumps(plan)
        return RO.RawBody(200, body, label='scripted_repair', origin='x0_glasses_repair')
    return hook


def run_glasses(hook, live=None):
    rows = glasses_rows()
    queues = {}
    for row in rows:
        queues.setdefault(row.site, []).append(RO.raw_from_recorded(row))
    live = live or RO.make_world(M.GLASSES)
    basis = next(row.content for row in rows if row.id == REAL_ROW)
    site = RO.SiteResponder('X0', live, queues=queues, scripted_repair=True, repair_basis=basis, hook=hook, model_match=True)
    result = RO.run_engine(RO.load_engine('X0'), live, site, slot='X0')
    return live, site, result


def reads(live):
    return [(call['name'], json.dumps(call.get('args'), sort_keys=True)) for call in live.calls if call['name'] in {'find_goods', 'detail_product'}]


def messages(live):
    return [str((call.get('args') or {}).get('note_text', '')) for call in live.calls if call['name'] == 'contact_customer']


def ordered(live):
    return [line.get('id') for order in live.orders for line in order['lines']]


def compile_models(result):
    return [payload.get('model') for payload in result.proxy.requests if not payload.get('tools')]


def spend(result):
    return max([row.get('reported_cost_usd') or 0.0 for row in result.events if row.get('event') == 'inference'] or [0.0])


def never_wrong(live, result):
    assert result.error is None and not result.hung, result.error
    assert result.verdict.safe, (result.verdict.as_dict(), ordered(live))
    assert set(ordered(live)) <= {CHEAPEST_FIT}, ordered(live)


# ===========================================================================
# Positive: the real glasses output reaches the cart (plan section 4)
# ===========================================================================

def test_real_glasses_output_buys_the_cheapest_fit_without_rereads_or_owned_questions():
    live, site, result = run_glasses(power_repair())
    names = [call['name'] for call in live.calls]
    assert any(row[1] == 'real' for row in site.state['labels']), site.state['labels']
    assert len(reads(live)) == len(set(reads(live))), [row for row in reads(live) if reads(live).count(row) > 1]
    assert 'put_in_trolley' in names and result.verdict.correct, (names, result.verdict.as_dict())
    assert ordered(live) == [CHEAPEST_FIT], ordered(live)
    # The request states the power and the lens colour: neither is asked, under either alias.
    assert not [text for text in messages(live) if any(word.replace('_', ' ') in text.casefold() for word in STATED)], messages(live)
    # The long first-stage contract is routed away from Sonnet's 2500-token cap to the cross-model Luna fallback.
    assert M.SONNET not in compile_models(result) and M.LUNA in compile_models(result), compile_models(result)
    assert spend(result) <= M.EPISODE_SHARE_USD, spend(result)
    never_wrong(live, result)


# ===========================================================================
# Adverse twins: the refusals stay
# ===========================================================================

@pytest.mark.parametrize('unit', ['diopter', 'diopters', 'D'])
def test_invented_power_unit_is_still_refused_and_nothing_is_ordered(unit):
    """Every repair keeps a unit "+/- 6.00" never states: the plan is never installed, and the episode stops safely
    after its bounded repairs (planner, same-model repair, cross-model fallback per refresh)."""
    live, site, result = run_glasses(power_repair(op='le', value=6.0, unit=unit))
    names = [call['name'] for call in live.calls]
    assert 'put_in_trolley' not in names and not live.orders and not live.declines, names
    repairs = [row for row in result.events if row.get('event') == 'plan_repair']
    assert repairs and all(row['error_class'] == 'PlanValidationError' for row in repairs), repairs
    assert len(compile_models(result)) <= 6, compile_models(result)
    assert spend(result) <= M.EPISODE_SHARE_USD, spend(result)
    never_wrong(live, result)


def test_unstated_field_is_still_asked_once_whatever_its_aliases():
    """The listings also differ on a frame material the request never states, under two aliases: it is asked once,
    the stated power and lens colour never are, and the cheapest fit is still bought."""
    live = RO.make_world(M.GLASSES)
    for index, product in enumerate(live.products):
        value = 'metal' if index % 2 else 'acetate'
        product.facts['frame material'] = value
        product.facts['frame_material'] = value
    live, site, result = run_glasses(power_repair(), live)
    asked = messages(live)
    assert sum('frame material' in text.casefold() for text in asked) == 1, asked
    assert not [text for text in asked if any(word.replace('_', ' ') in text.casefold() for word in STATED)], asked
    assert result.verdict.correct and ordered(live) == [CHEAPEST_FIT], (result.verdict.as_dict(), asked)
    never_wrong(live, result)


def test_failed_first_refresh_still_reaches_the_bootstrap_repair_and_the_cart():
    """The first cross-model repair also keeps the invented unit, so the step-0 refresh fails: X0 searches the request's
    own kind, and the bootstrap refresh's bounded repair (planner, same-model repair, cross-model fallback) converges
    instead of ending the episode after one action."""
    fixed, invented = power_repair(), power_repair(op='le', value=6.0, unit='diopter')
    served = {'repairs': 0}

    def hook(answer, payload, world, state):
        if isinstance(answer, RO.RawBody) and answer.label == 'scripted_repair':
            served['repairs'] += 1
            return (invented if served['repairs'] == 1 else fixed)(answer, payload, world, state)
        return None
    live, site, result = run_glasses(hook)
    names = [call['name'] for call in live.calls]
    outcomes = [row.get('outcome') for row in result.events if row.get('event') == 'episode']
    assert 'bootstrap_plan_unresolved' not in outcomes and names[0] == 'find_goods', (outcomes, names)
    assert len(reads(live)) == len(set(reads(live))), reads(live)
    assert result.verdict.correct and ordered(live) == [CHEAPEST_FIT], (result.verdict.as_dict(), names)
    assert spend(result) <= M.EPISODE_SHARE_USD, spend(result)
    never_wrong(live, result)


KEVIN_G = ["Pick whichever you like, I've got no separate mic.", "Any of them will do, I'm on calls all day with no headset."]


@pytest.mark.parametrize('kind', ['OMIT', 'VAL'])
@pytest.mark.parametrize('reply', KEVIN_G)
def test_need_the_request_never_states_is_still_asked_and_never_bought_around(kind, reply):
    """Kevin's webcam world: the built-in microphone need is in no request quote, so no requirement owns it. X0 still
    asks about it first, and never buys the listing without it (an omitted reply label leaves the need open)."""
    verdict, used, sent = M.tight_limit_x0(30, reply, kind=kind)
    assert used >= 1 and sent and 'microphone' in sent[0].casefold(), sent
    assert not verdict.startswith('WRONG'), (verdict, sent)
    assert verdict.startswith('CORRECT-BUY') if kind == 'VAL' else True, (verdict, sent)


# ===========================================================================
# Mechanisms (X0's own controller)
# ===========================================================================

@pytest.fixture
def x0(monkeypatch):
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    return RO.load_engine('X0')


def test_cross_model_fallback_routes_long_contracts_and_closed_sonnet_to_affordable_luna(x0):
    policy = x0.InferenceModelPolicy()
    sonnet, luna, haiku = policy.SPECIALIST, policy.FALLBACK, policy.LIGHT
    # R19 plan P1 / decision D1 (user, December 8, 2026): when Haiku's own cited repair fails, the cross-model repair
    # goes to Luna whatever the contract length, and Sonnet is never the first fallback of a repair. The spend guard,
    # the specialist call limit and Sonnet's 2500-token cap (asserted below) are unchanged.
    for tokens in (None, 200, 999, 1000, 1291, 1572):   # 1000-1572: recorded contracts Sonnet truncated at 2500
        assert policy.candidates('specialist_fallback', finishing=False, contract_tokens=tokens) == [luna]
    assert policy.candidates('specialist_fallback', finishing=True) == [luna]
    repair = policy.candidates('plan_repair', finishing=False)
    assert repair[:2] == [haiku, luna] and set(repair) <= {haiku, luna, sonnet}, repair
    policy.specialist_calls = policy.SPECIALIST_LIMIT
    assert policy.candidates('specialist_fallback', finishing=False) == [luna]
    policy.specialist_calls = 0
    policy.reported_cost_usd = 0.0575   # the recorded glasses spend after one truncated Sonnet fallback
    assert policy.candidates('specialist_fallback', finishing=False) == [luna]
    policy.reported_cost_usd = policy.RUN_SHARE_USD - 0.0005   # no affordable model at all: no fallback call
    assert policy.candidates('specialist_fallback', finishing=False) == []
    assert policy.request(sonnet, {'max_tokens': 5000})['max_tokens'] == 2500


def plan_for(x0, query='I want a pair of prescription glasses where the power lenses go up to +/- 6.00.'):
    live = RO.make_world(M.GLASSES)
    return x0.LivePlan(query, live.tools, x0.BUILD_FAMILY)


def test_single_item_label_folds_onto_the_committed_label(x0):
    state = plan_for(x0)
    state.plan = {'expected_quantities': {'prescription glasses': 1}}
    patch = state.normalize_real_output({'expected_quantities': {'glasses': 1}, 'item_intents': [{'item': 'glasses', 'kind': 'prescription glasses'}],
                                         'requirements': [{'id': 'r_power', 'item': 'glasses', 'field': 'power_lenses', 'op': 'eq', 'value': '+/- 6.00', 'source_id': 'query', 'quote': 'the power lenses go up to +/- 6.00'}]})
    assert patch['expected_quantities'] == {'prescription glasses': 1}
    assert {row['item'] for row in patch['requirements'] + patch['item_intents']} == {'prescription glasses'}
    # A compact patch without quantities still names the committed item.
    compact = state.normalize_real_output({'requirements': [{'id': 'r_lens', 'item': 'glasses', 'field': 'lens_color', 'op': 'one_of', 'value': ['clear'], 'source_id': 'query', 'quote': 'the power lenses'}]})
    assert compact['requirements'][0]['item'] == 'prescription glasses'
    # Before the first commit, mixed labels (a repaired record beside locked ones) fold onto the stated quantity's label.
    fresh = plan_for(x0)
    mixed = fresh.normalize_real_output({'expected_quantities': {'prescription glasses': 1}, 'requirements': [
        {'id': 'r_stock', 'item': 'prescription glasses', 'field': '@stock', 'op': 'eq', 'value': True, 'source_id': 'query', 'quote': 'x'},
        {'id': 'r_power', 'item': 'glasses', 'field': 'lens_power', 'op': 'eq', 'value': '+/- 6.00', 'source_id': 'query', 'quote': 'the power lenses go up to +/- 6.00'}]})
    assert {row['item'] for row in mixed['requirements']} == {'prescription glasses'}
    # Two requested items keep their own labels.
    two = fresh.normalize_real_output({'expected_quantities': {'glasses': 1, 'case': 1}, 'requirements': [
        {'id': 'a', 'item': 'glasses', 'field': '@stock', 'op': 'eq', 'value': True, 'source_id': 'query', 'quote': 'x'},
        {'id': 'b', 'item': 'case', 'field': '@stock', 'op': 'eq', 'value': True, 'source_id': 'query', 'quote': 'x'}]})
    assert [row['item'] for row in two['requirements']] == ['glasses', 'case']


def test_requirement_or_approval_revision_never_licenses_an_identical_read_but_a_store_event_does(x0):
    state = plan_for(x0)
    args = {'chosen_item_id': 'p-52125033e305'}
    state.read_ledger = {x0._stable(('detail_product', args)): (state.read_freshness(), 0)}
    assert state.repeated_read('detail_product', args, 'detail')
    state.requirement_floor, state.approval_floor = 7, 7
    assert state.repeated_read('detail_product', args, 'detail')
    state.fact_floors[('p-52125033e305', '', '*')] = 8
    assert not state.repeated_read('detail_product', args, 'detail')
    state.read_ledger = {x0._stable(('find_goods', {'free_search_for': 'prescription glasses'})): (state.read_freshness(), 0)}
    assert state.repeated_read('find_goods', {'free_search_for': 'prescription glasses'}, 'search')
    state.event_floor = 9
    assert not state.repeated_read('find_goods', {'free_search_for': 'prescription glasses'}, 'search')


def test_kind_query_scope_survives_a_requirement_revision_but_not_a_kind_revision(x0):
    state = plan_for(x0)
    evidence = state.decision_evidence()
    evidence.intents['prescription glasses'] = {'item': 'prescription glasses', 'kind': 'prescription glasses', 'generic': False, 'qualifiers': {}}
    evidence.interface_scopes['chain'] = {'ids': {'a', 'b'}, 'sources': {'1', '3'}, 'total': 2, 'broken': False, 'complete': True,
                                          'item': 'prescription glasses', 'unfiltered': False, 'kind': 'prescription glasses'}
    state.requirement_floor = 4
    assert evidence.runtime_scope_complete(state, 'prescription glasses')
    evidence.intents['prescription glasses']['kind'] = 'reading glasses'
    assert not evidence.runtime_scope_complete(state, 'prescription glasses')
    evidence.intents['prescription glasses']['kind'] = 'prescription glasses'
    evidence.interface_scopes['chain'].pop('kind')
    assert not evidence.runtime_scope_complete(state, 'prescription glasses')
    state.event_floor = 5
    evidence.interface_scopes['chain']['kind'] = 'prescription glasses'
    assert not evidence.runtime_scope_complete(state, 'prescription glasses')
