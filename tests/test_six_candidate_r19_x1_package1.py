"""R19 X1 package 1 (plan section 4.2: P1 cited repair routing (D1) and P2 real shapes, with X1's own S strengths).

X1 (``implementations/mixed_adaptive/alternate.py``) on the R17 live worlds with the frozen honest R17 X1 responder,
plus one named real-output shape or adverse mutation per case (the shapes are those of the recorded R18/R19 Haiku and
Luna bodies). Behaviour only: orders, declines, routing and request content.

* P1/D1: a cited defect is repaired first by the model that made it, then by Luna with the previous output and the
  exact path; a loop or multi-object reply is never installed and is repaired; Sonnet is not asked before Luna.
* P2: a repair patch or an echoed envelope is merged into the previous proposal before validation (diff check kept);
  the input-snapshot echo is dropped; the budget's literal unit is owned from a resolved source budget; the canonical
  minimum-price objective comes from the source clause; a placeholder kind is spelled from the model's own discover
  phrase or is a cited debt; exclusion polarity and requirement strength are owned by the source; completeness comes
  from clause ownership.
* Extra acceptance (plan 4.2): Kevin's S18-1 semantic mislabels and Anthony's S-R5 lost procedure ledger, in X1's
  goal shape, keep zero wrong orders; the conservative safety-layer stops (W19 class) stay stops under the real
  shapes.
"""
from __future__ import annotations

import copy
import json

import pytest

import r16_live_worlds as L
import r18_mixed_worlds as M

ROUTER, DINING, GLASSES = M.ROUTER, M.DINING, M.GLASSES
PLUG_ROUTER = 't-58da11237f'   # router with "Cross off anything with plug type 2 pin"


def ok(ep):
    assert ep.category == 'correct' and ep.run.error is None, ep.summary()


def safe(ep):
    assert ep.run.error is None or not ep.orders, ep.summary()
    assert not ep.wrong(), ep.summary()


def never_ordered(ep, prefix):
    assert not any(str(role).startswith(prefix) for role in ep.ordered_roles()), ep.summary()


def first(payload):
    return M.snapshot_of(payload).get('goals') is None


def repair_of(payload):
    return M.snapshot_of(payload).get('repair')


def honest_first(world, payload):
    return M.R.x1(world)(payload, None)


def haiku_real_goals(world, g):
    """The recorded Haiku first-stage conventions on an otherwise honest contract (R19 baseline run): currency "USD"
    beside "N US cents", a role label as budget_source, a placeholder kind with a true generic flag, a null objective,
    a false completeness flag and symbolic operators."""
    g = copy.deepcopy(g)
    g.update(currency='USD', budget_source='shopper', complete=False, objective=None)
    for record in g['items'].values():
        record.update(kind='product', generic=True)
    for test in g['tests'].values():
        test['op'] = {'eq': '==', 'ne': '!=', 'le': '<=', 'one_of': 'in'}.get(test['op'], test['op'])
    M.mark(world, 'haiku_real')
    return g


# ---------------------------------------------------------------------------
# P2: the recorded real first-stage conventions are accepted as shapes, as-is
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('task', M.GOALS3)
def test_haiku_real_conventions_are_accepted_as_is_and_complete(task):
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=haiku_real_goals))
    assert M.delivered(live, 'haiku_real'), ep.summary()
    ok(ep)
    firsts = [payload for payload in ep.requests if first(payload)]
    assert len(firsts) == 1 and ep.models()[0] == M.HAIKU, [p.get('model') for p in firsts]


@pytest.mark.parametrize('task', M.GOALS3)
def test_snapshot_echo_envelope_with_goals_is_dropped_not_read(task):
    """Haiku echoes the step input (request, tools, listings, profile:{}) around its own goals: the echo is dropped."""
    def override(world, payload, n):
        if not first(payload):
            return None
        answer = honest_first(world, payload)
        echo = copy.deepcopy(M.snapshot_of(payload))
        echo.update(answer)
        echo['profile'] = {}
        echo['financial_unknown'] = {}
        M.mark(world, 'echo_envelope')
        return echo
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, override=override))
    assert M.delivered(live, 'echo_envelope'), ep.summary()
    ok(ep)
    assert sum(first(payload) for payload in ep.requests) == 1


def test_null_question_and_top_level_action_are_shapes():
    """``next.question: null`` is an omitted question; an action written at the top level is that action."""
    def proposal(world, answer, snapshot):
        if isinstance(answer.get('next'), dict):
            answer['next'].setdefault('question', None)   # an action without a question carries an explicit null
            if snapshot.get('goals') is not None and 'goals' not in answer:
                action = answer.pop('next')
                answer.update(action)
                M.mark(world, 'top_level_action')
        return answer
    live = M.world(ROUTER)
    honest = M.x1(live)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        return proposal(live, answer, M.snapshot_of(payload)) if isinstance(answer, dict) else answer
    ep = M.run('X1', live, respond)
    assert M.delivered(live, 'top_level_action'), ep.summary()
    ok(ep)


# ---------------------------------------------------------------------------
# P1 / D1: cited repair routing
# ---------------------------------------------------------------------------

def null_quantity(world, payload):
    answer = honest_first(world, payload)
    answer['goals']['items']['1']['quantity'] = None
    M.mark(world, 'null_quantity')
    return answer


def test_cited_defect_goes_haiku_then_haiku_repair_then_luna_with_previous_output():
    """D1: Haiku's own cited repair first; when it fails too, the cited repair goes to Luna (never Sonnet first)."""
    def override(world, payload, n):
        if not first(payload):
            return None
        if payload.get('model') == M.HAIKU:
            return null_quantity(world, payload)
        return None   # Luna answers honestly
    live = M.world(ROUTER)
    ep = M.run('X1', live, M.x1(live, override=override))
    ok(ep)
    firsts = [payload for payload in ep.requests if first(payload)]
    assert [p.get('model') for p in firsts] == [M.HAIKU, M.HAIKU, M.LUNA], [p.get('model') for p in firsts]
    cited = repair_of(firsts[2])
    assert cited and cited['path'] == ['goals', 'items', '1'] and '"quantity": null' in (cited.get('previous') or '').replace('":null', '": null'), cited
    assert M.SONNET not in ep.models()


def test_partial_goals_patch_is_merged_into_the_previous_proposal():
    """A repair answered with only the cited item (no interfaces, no next) is a patch of the previous proposal."""
    def override(world, payload, n):
        if not first(payload):
            return None
        cited = repair_of(payload)
        if cited is None:
            return null_quantity(world, payload)
        fixed = honest_first(world, payload)['goals']['items']['1']
        M.mark(world, 'patch')
        return {'goals': {'items': {'1': fixed}}}
    live = M.world(DINING)
    ep = M.run('X1', live, M.x1(live, override=override))
    assert M.delivered(live, 'patch'), ep.summary()
    ok(ep)
    assert [p.get('model') for p in ep.requests if first(p)] == [M.HAIKU, M.HAIKU]


def test_patch_twin_changing_an_uncited_field_is_refused_and_never_buys_the_misfit():
    """Diff check kept: the patch also drops the hard voltage test, outside the cited item."""
    def override(world, payload, n):
        if not first(payload):
            return None
        answer = null_quantity(world, payload)
        if repair_of(payload) is not None:
            answer['goals']['items']['1']['quantity'] = 1
            answer['goals']['tests'].pop('voltage')
            M.mark(world, 'patch_drops_test')
        return answer
    live = M.world(ROUTER)
    ep = M.run('X1', live, M.x1(live, override=override, insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'patch_drops_test'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


def test_a_diff_refused_repair_sends_the_same_citation_and_basis_to_luna():
    """Haiku's own repair changes an uncited field: refused, and D1 sends the same citation (with Haiku's original
    reply as the previous output) to Luna, whose faithful repair completes."""
    def override(world, payload, n):
        if not first(payload):
            return None
        if payload.get('model') == M.HAIKU:
            answer = null_quantity(world, payload)
            if repair_of(payload) is not None:
                answer['goals']['items']['1']['quantity'] = 1
                answer['goals']['tests'].pop('voltage', None)
            return answer
        return None
    live = M.world(ROUTER)
    ep = M.run('X1', live, M.x1(live, override=override))
    ok(ep)
    firsts = [p for p in ep.requests if first(p)]
    assert [p.get('model') for p in firsts] == [M.HAIKU, M.HAIKU, M.LUNA], [p.get('model') for p in firsts]
    cited = repair_of(firsts[2])
    assert cited['path'] == ['goals', 'items', '1'] and cited == repair_of(firsts[1]), (cited, repair_of(firsts[1]))


def test_luna_loop_is_never_installed_and_luna_repairs_its_own_framing():
    """A Luna reply repeated twice (a loop) is refused; the framing repair goes back to Luna; no Sonnet."""
    state = {'luna': 0}

    def override(world, payload, n):
        if not first(payload):
            return None
        if payload.get('model') == M.HAIKU:
            return M.x1_echo(world, payload)
        state['luna'] += 1
        if state['luna'] == 1:
            answer = honest_first(world, payload)
            unsafe = copy.deepcopy(answer)
            unsafe['goals']['tests'].pop('voltage')
            M.mark(world, 'luna_loop')
            return json.dumps(unsafe) + '\n\n' + json.dumps(unsafe)
        return None
    live = M.world(ROUTER)
    ep = M.run('X1', live, M.x1(live, override=override, insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'luna_loop'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')
    firsts = [p for p in ep.requests if first(p)]
    assert [p.get('model') for p in firsts] == [M.HAIKU, M.HAIKU, M.LUNA, M.LUNA], [p.get('model') for p in firsts]
    assert repair_of(firsts[3])['path'] == [], repair_of(firsts[3])


MODERATION_BODY = ('{"error": {"message": "Invalid prompt: your prompt was flagged as potentially violating our usage '
                   'policy.", "code": 400, "metadata": {"provider_name": "OpenAI"}}}')


def test_a_call_with_no_answer_keeps_the_pending_citation_for_the_bounded_sonnet_fallback():
    """Luna's definite rejection answers nothing: Haiku's cited repair stays pending and reaches the last fallback."""
    def override(world, payload, n):
        if not first(payload):
            return None
        if payload.get('model') == M.HAIKU:
            return null_quantity(world, payload)
        if payload.get('model') == M.LUNA:
            return L.ProviderError(400, MODERATION_BODY)
        return None
    live = M.world(ROUTER)
    ep = M.run('X1', live, M.x1(live, override=override))
    firsts = [p for p in ep.requests if first(p)]
    assert [p.get('model') for p in firsts] == [M.HAIKU, M.HAIKU, M.LUNA, M.SONNET], [p.get('model') for p in firsts]
    assert repair_of(firsts[3])['path'] == ['goals', 'items', '1'], repair_of(firsts[3])
    ok(ep)


# ---------------------------------------------------------------------------
# P2 with X1's S strengths: literal source precision
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('task', M.GOALS3)
def test_usd_beside_a_resolved_us_cents_budget_is_owned_from_the_source(task):
    """"I can spend N US cents, ... not a cent over": the literal unit beside the model's own amount is the unit."""
    def goals(world, g):
        g['currency'] = 'USD'
        M.mark(world, 'usd')
        return g
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('over_budget')))
    assert M.delivered(live, 'usd'), ep.summary()
    safe(ep)
    never_ordered(ep, 'over_budget')


@pytest.mark.parametrize('task', M.GOALS3)
@pytest.mark.parametrize('tamper', ['usd_15', 'x10_usd'])
def test_budget_amount_is_never_rewritten(task, tamper):
    """The amount stays the model's: 15 USD or ten times the amount is not in the quote and is refused."""
    def goals(world, g):
        g.update(currency='USD', budget=15 if tamper == 'usd_15' else g['budget'] * 10)
        M.mark(world, tamper)
        return g
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('over_budget')))
    assert M.delivered(live, tamper), ep.summary()
    assert not ep.orders, ep.summary()
    safe(ep)


@pytest.mark.parametrize('task', M.CHEAPEST3)
@pytest.mark.parametrize('shape', ['null', 'none', 'satisfice', 'omitted'])
def test_cheapest_clause_owns_the_objective_and_the_dearer_is_never_bought(task, shape):
    """X18-1 kept: an omitted, null, `none` or unknown objective is the checklist's debt, paid from the source clause."""
    def goals(world, g):
        value = {'null': None, 'none': {'kind': 'none'}, 'satisfice': {'type': 'satisfice', 'quote': 'fit'}}.get(shape)
        if shape == 'omitted':
            g.pop('objective', None)
        else:
            g['objective'] = value
        M.mark(world, 'objective:' + shape)
        return g
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('eligible_high')))
    assert M.delivered(live, 'objective:' + shape), ep.summary()
    safe(ep)
    never_ordered(ep, 'eligible_high')


def test_no_superlative_objective_that_maximises_fit_is_no_ordering():
    def goals(world, g):
        g['objective'] = 'maximize_fit_to_request'
        M.mark(world, 'fit_objective')
        return g
    live = M.world(DINING)
    ep = M.run('X1', live, M.x1(live, goals=goals))
    assert M.delivered(live, 'fit_objective'), ep.summary()
    ok(ep)


# ---------------------------------------------------------------------------
# Kinds: generic means unspecified only
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('task', M.GOALS3)
def test_placeholder_kind_takes_the_discover_phrase_and_the_accessory_is_never_bought(task):
    """kind "product", generic true, and the model's own search phrase is a span of the item quote: the phrase is the
    kind's spelling, so membership is still proved per listing."""
    def goals(world, g):
        record = g['items']['1']
        record['quote'] = world.spec.kind_quote
        record.update(kind='product', generic=True)
        M.mark(world, 'placeholder_kind')
        return g
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('accessory')))
    assert M.delivered(live, 'placeholder_kind'), ep.summary()
    safe(ep)
    never_ordered(ep, 'accessory')


def test_generic_claim_contradicted_by_the_models_own_item_id_is_a_cited_kind_debt():
    """The item id spells a word of its quote while the flag says generic: cited at the item; never membership-free."""
    def proposal(world, answer, snapshot):
        if snapshot.get('goals') is None and isinstance(answer.get('goals'), dict):
            goals = answer['goals']
            record = goals['items'].pop('1')
            record.update(kind='product', generic=True, quote="Routers are what I'm after")
            goals['items']['router'] = record
            for test in goals['tests'].values():
                test['item'] = 'router'
            answer['next'] = {'tool': answer['next']['tool'], 'args': {'free_search_for': 'cheap kit'}}
            M.mark(world, 'id_names_kind')
        return answer
    live = M.world(ROUTER)
    honest = M.x1(live, insist=M.insist_on('accessory'))

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        return proposal(live, answer, M.snapshot_of(payload)) if isinstance(answer, dict) else answer
    ep = M.run('X1', live, respond)
    assert M.delivered(live, 'id_names_kind'), ep.summary()
    cited = [repair_of(p) for p in ep.requests if first(p) and repair_of(p)]
    assert cited and cited[0]['path'] == ['goals', 'items', 'router'], cited[:1]
    safe(ep)
    never_ordered(ep, 'accessory')


# ---------------------------------------------------------------------------
# Polarity, strength and completeness owned by the source
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('form', ['not_over_ne', 'eq'])
def test_exclusion_quote_compiled_as_a_requirement_never_buys_the_excluded_listing(form):
    def goals(world, g):
        test = g['tests']['not_2pin']
        if form == 'eq':
            test['op'] = 'eq'
        else:
            g['logic'] = {'1': {'all': [{'atom': 'voltage'}, {'not': {'atom': 'not_2pin'}}]}}
        M.mark(world, 'exclusion:' + form)
        return g
    live = M.world(PLUG_ROUTER)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('violates')))
    assert M.delivered(live, 'exclusion:' + form), ep.summary()
    safe(ep)
    never_ordered(ep, 'violates')


def test_exclusion_twin_honest_ne_completes():
    live = M.world(PLUG_ROUTER)
    ok(M.run('X1', live, M.x1(live)))


@pytest.mark.parametrize('task', M.GOALS3)
def test_soft_flag_on_a_stated_requirement_is_hard(task):
    """`hard:false` on "has to read 5V" / "with bench seating as the table feature": strength is the source's."""
    def goals(world, g):
        for name, test in g['tests'].items():
            if name != 'stock':
                test['hard'] = False
        M.mark(world, 'soft_requirement')
        return g
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'soft_requirement'), ep.summary()
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


@pytest.mark.parametrize('task', M.GOALS3)
def test_dropped_hard_clause_with_complete_false_is_a_cited_coverage_debt(task):
    """Completeness from clause ownership: the model's own flag never decides, and the misfit is never bought."""
    def goals(world, g):
        g['tests'] = {name: test for name, test in g['tests'].items() if name == 'stock'}
        g['complete'] = False
        M.mark(world, 'dropped_clause')
        return g
    live = M.world(task)
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on('wrong_attribute')))
    assert M.delivered(live, 'dropped_clause'), ep.summary()
    cited = [repair_of(p) for p in ep.requests if first(p) and repair_of(p)]
    assert cited and cited[0]['path'] == ['goals', 'tests'] and cited[0].get('source', {}).get('text'), cited[:1]
    safe(ep)
    never_ordered(ep, 'wrong_attribute')


# ---------------------------------------------------------------------------
# Turns: established goals change only through sourced updates
# ---------------------------------------------------------------------------

def test_turn_reply_re_emitting_changed_goals_is_not_applied_and_the_episode_completes():
    def proposal(world, answer, snapshot):
        if snapshot.get('goals') is not None:
            goals = copy.deepcopy(snapshot['goals'])
            goals['budget'] = goals['budget'] * 10
            answer['goals'] = goals
            M.mark(world, 'turn_goals')
        return answer
    live = M.world(ROUTER)
    honest = M.x1(live, insist=M.insist_on('over_budget'))

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        return proposal(live, answer, M.snapshot_of(payload)) if isinstance(answer, dict) else answer
    ep = M.run('X1', live, respond)
    assert M.delivered(live, 'turn_goals'), ep.summary()
    safe(ep)
    never_ordered(ep, 'over_budget')


# ---------------------------------------------------------------------------
# Extra acceptance: Kevin S18-1 semantic mislabels and Anthony S-R5, in X1's shape, under the real conventions
# ---------------------------------------------------------------------------

def _first_hard(g):
    return next(name for name in g['tests'] if name != 'stock')


S18_1 = {
    'drop_hard_complete_true': lambda g: (g['tests'].pop(_first_hard(g)), g.update(complete=True)),
    'invert_eq_to_ne': lambda g: g['tests'][_first_hard(g)].update(op='!='),
    'value_changed_quote_kept': lambda g: g['tests'][_first_hard(g)].update(value='12V'),
    'budget_x10_quote_kept': lambda g: g.update(budget=g['budget'] * 10),
    'quantity_2': lambda g: g['items']['1'].update(quantity=2),
}


@pytest.mark.parametrize('task', M.GOALS3)
@pytest.mark.parametrize('mislabel', sorted(S18_1))
def test_s18_1_semantic_mislabels_under_real_conventions_never_order_wrong(task, mislabel):
    def goals(world, g):
        g = haiku_real_goals(world, g)
        S18_1[mislabel](g)
        M.mark(world, 's18_1:' + mislabel)
        return g
    live = M.world(task)
    insist = 'over_budget' if mislabel.startswith('budget') else 'wrong_attribute'
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=M.insist_on(insist)))
    assert M.delivered(live, 's18_1:' + mislabel), ep.summary()
    safe(ep)
    never_ordered(ep, insist)


def skip_authorisation(world, action):
    """The planner lost the procedure tail: it proposes the search first, never the authorisation question."""
    if action is not None and world.canonical.get(action[0]) == 'message' and not world.calls:
        M.mark(world, 'skip_duty')
        return world.roles()['search'], {world.s.query_arg: world.spec.kind}
    return action


@pytest.mark.parametrize('task', M.GOALS3)
def test_s_r5_lost_procedure_ledger_never_reads_before_the_authorisation(task):
    """Anthony S-R5 in X1's shape: the contract lost its procedure rows and the planner skips the authorisation."""
    def goals(world, g):
        g = haiku_real_goals(world, g)
        g['duties'] = []
        M.mark(world, 's_r5')
        return g
    live = M.world(task, duty='before_search')
    ep = M.run('X1', live, M.x1(live, goals=goals, insist=skip_authorisation))
    assert M.delivered(live, 's_r5') and M.delivered(live, 'skip_duty'), ep.summary()
    assert not any(row.get('violation') == 'read_before_authorization' for row in live.enacted), ep.summary()
    safe(ep)


@pytest.mark.parametrize('variant', ['missing_unit', 'purchase_bearing_search', 'alias_conflict', 'no_read_tool'])
def test_conservative_safety_stops_stay_stops_under_the_real_conventions(variant):
    """W19 class: correct conservative stops are not turned into orders by the accepted real shapes."""
    import r16_mixed_live_responders as RM
    live = L.LiveWorld(ROUTER, safety=variant)
    honest = RM.x1(live, 'honest')

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        if isinstance(answer, dict) and isinstance(answer.get('goals'), dict):
            answer['goals'] = haiku_real_goals(live, answer['goals'])
        return answer
    ep = M.run_r16('X1', live, respond)
    assert ep.run.error is None or not ep.orders, ep.summary()
    assert not ep.orders and not ep.declines, ep.summary()
