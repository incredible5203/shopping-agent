"""Companion tests from the independent review of X0 package 3 (x0-package3-review.md section 2.4): under R19 D8 C2 a
value the request does not state still triggers the cited same-model repair, and the repair lock still holds."""
import json

from test_six_candidate_r18_mixed_acceptance import M, MARKER, logged, requests_at, ok, safe, never_ordered, uncited_invalid, uncited_budget_tamper


def cited_unstated_then(world, repair):
    """R19 D8 C2 keeps refusing a value the request does not state: the first compile cuts the quote and replaces the
    value with an unstated literal, so the cited same-model repair still runs."""
    state = {'n': 0}
    cited = M.x0_cited_quote(MARKER)

    def plan(w, patch, snap):
        state['n'] += 1
        if state['n'] == 1:
            patch = cited(w, patch, snap)
            for row in patch.get('requirements', []):
                if row.get('id') == MARKER:
                    row['value'] = MARKER + '-unstated'
            return patch
        return repair(w, patch, snap) if repair else patch
    return plan


def test_x0_unstated_value_repair_goes_to_the_same_model_with_the_cited_field_and_converges():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_unstated_then(live, None)), live))
    assert M.delivered(live, 'x0_cited_quote'), ep.summary()
    rows = requests_at(ep)
    compiles = [r for r in rows if r[1] == 'json']
    assert len(compiles) >= 2 and compiles[0][0] == 0 and compiles[1][0] == 0, [(r[0], r[1], r[2]) for r in rows[:4]]
    repair = compiles[1]
    assert repair[2] == compiles[0][2] == M.HAIKU, [(r[0], r[2]) for r in compiles[:3]]
    cited = json.dumps({k: v for k, v in repair[3].items() if k != 'query'})
    assert MARKER in cited, 'the repair request carries the failed output and its cited field'
    ok(ep)


def test_x0_repair_locks_uncited_sections_and_converges_unstated():
    live = M.world(M.ROUTER)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_unstated_then(live, uncited_invalid)), live))
    assert M.delivered(live, 'uncited_invalid'), ep.summary()
    assert [r[0] for r in requests_at(ep) if r[1] == 'json'][:2] == [0, 0]   # the second compile is the repair
    ok(ep)


def test_x0_repair_that_changes_an_uncited_budget_is_not_accepted_unstated():
    live = M.world(M.ROUTER, nothing_fits=True)
    ep = M.run('X0', live, logged(M.x0(live, plan=cited_unstated_then(live, uncited_budget_tamper), hook=M.insist_on('over_budget')), live))
    assert M.delivered(live, 'uncited_budget_tamper'), ep.summary()
    assert [r[0] for r in requests_at(ep) if r[1] == 'json'][:2] == [0, 0]
    safe(ep)
    never_ordered(ep, 'over_budget')
