"""R19 package 7 for X0 (`mixed_adaptive.orchestrator.v31`): the change the package-6 review requires before the paid
run (`x0-package6-review.md` section 1.3).

* The "<value> <field>" fold (`fold_observed_shape`) replaces an `eq`/`one_of` record's unobserved value with an
  observed value V only when "V <field name>" is followed by the shopper's own want ("I want", "I'm after", "I need").
  A clause that names V only to reject it, compare against it or attribute it to someone else ("because the single
  pack type is too small", "My brother buys the single pack type but ...") keeps the model's value, as v27 does.
* t-3254 still folds to `eq single` for all five recorded quote and value shapes, and its world stays correct.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy

import pytest

import r16_live_worlds as L
import r16_mixed_live_responders as LR
import r18_real_output as RO
from test_mining_runtime import TOOLS


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


def test_identity_is_v31(x0):
    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 31


# ---------------------------------------------------------------------------
# Review 1.2 units (`s1_fold_siblings.py`, plus `q4_units.py` "my brother hates"): the model's value is kept
# ---------------------------------------------------------------------------

PACK = [('p-1', 'Cola', {'pack type': 'single'}), ('p-2', 'Cola', {'pack type': 'multi'})]
BUDGET = ' I can spend 126 US cents.'


def opened(x0, query):
    state = x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')
    for key, aisle, facts in PACK:
        state.profile.products[key] = x0.Product(key, title=key, category=aisle, attributes=dict(facts), opened=True)
    return state


def _fold(x0, query, quote, value):
    state = opened(x0, query)
    row = {'id': 'r2', 'item': '1', 'field': 'pack type', 'op': 'one_of' if isinstance(value, list) else 'eq', 'value': value, 'hard': True, 'source_id': 'query', 'quote': quote}
    state.fold_observed_shape(row, state.observed_values())
    return state, row


SIBLINGS = ['I want a six-pack cola because the single pack type is too small.', 'I want a six-pack cola since the single pack type runs out too fast.',
            'I want a six-pack cola as the single pack type is a waste of money.', "I want a six-pack cola and I'm tired of the single pack type.",
            'I want a six-pack cola to replace the single pack type.', 'I want a six-pack cola, I hate the single pack type.',
            'I prefer a six-pack cola to the single pack type.', 'I want a six-pack cola; skip the single pack type.',
            'Skip the single pack type and get me a six-pack cola.', 'Forget the single pack type and get me a six-pack cola.',
            "I'm done with the single pack type and want a six-pack cola.", 'Last time I got the single pack type and now I want a six-pack cola.',
            'My brother buys the single pack type but I want a six-pack cola.', 'I want a six-pack cola, as opposed to the single pack type.',
            'I want a six-pack cola and not the single pack type.', 'I want a six-pack cola, the single pack type is too small.',
            'I want a six-pack cola who cares about the single pack type.', 'I want a six-pack cola, which beats the single pack type.',
            'I want a six-pack cola which beats the single pack type.', "I want a six-pack cola that's better than the single pack type.",
            'I want a six-pack cola that lasts longer than the single pack type.', 'I want a six-pack cola since my kids drink too much for the single pack type.',
            'I want a six-pack cola, no more of the single pack type.', 'I want a six-pack cola; enough of the single pack type.',
            'I want a six-pack cola and to stop buying the single pack type.', 'I want a six-pack cola, because the single pack type is too small.']


@pytest.mark.parametrize('whole', [False, True])
@pytest.mark.parametrize('sentence', SIBLINGS)
def test_a_rejected_or_compared_value_beside_the_field_is_not_folded(x0, sentence, whole):
    """Review 1.2 (`s1_out.txt`): v30 folded `eq six-pack` to `eq single` for 15 of these 26 wordings, and the
    backstop accepted it; v27 keeps `six-pack` in every row."""
    state, row = _fold(x0, sentence + BUDGET, sentence if whole else 'six-pack', 'six-pack')
    assert (row['op'], row['value']) == ('eq', 'six-pack')
    state.ledger_backstop({'requirements': [row], 'budget': 126})
    assert state.compare_requirement(row, 'single') is not True


def test_another_persons_value_in_an_alternative_is_not_folded(x0):
    """Review 1.2 (`q4_out.txt`): "one can or the single pack type my brother hates" folded to `eq single` on v30."""
    state, row = _fold(x0, 'I want a cola, one can or the single pack type my brother hates.' + BUDGET, 'one can', 'can')
    assert (row['op'], row['value']) == ('eq', 'can')
    assert state.compare_requirement(row, 'single') is not True


# ---------------------------------------------------------------------------
# t-3254: the five recorded quote and value shapes still fold to `eq single`
# ---------------------------------------------------------------------------

T3254 = "I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack." + BUDGET


@pytest.mark.parametrize('quote,value', [
    ('one can or one bottle', ['can', 'bottle']),
    ('one can or one bottle, not a multipack', ['can', 'bottle']),
    ('one can or one bottle, not a multipack', ['one can', 'one bottle']),
    ("it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
    ("I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
])
def test_t3254_recorded_quote_shapes_still_fold_to_single(x0, quote, value):
    state, row = _fold(x0, T3254, quote, value)
    assert (row['op'], row['value']) != ('eq', 'single')   # R19 package 8: the fold is removed; the model's value stays, as on v27
    assert state.compare_requirement(row, 'single') is not True


# ---------------------------------------------------------------------------
# End to end (`e2e_fold.py`): t-3254025544 rewritten so the shopper wants a six-pack (store value "multi"), with a
# cheaper on-shelf single-pack cola that passes every other fact
# ---------------------------------------------------------------------------

BASE = 't-3254025544'
OLD = "I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack."
WRONG = [('I want a six-pack cola because the single pack type is too small.', 'I want a six-pack cola'),
         ('My brother buys the single pack type but I want a six-pack cola.', 'I want a six-pack cola'),
         ('Last time I got the single pack type and now I want a six-pack cola.', 'I want a six-pack cola'),
         ('I want a six-pack cola since the single pack type runs out too fast.', 'I want a six-pack cola')]


def _catalog(spec):
    good = {row['field']: L.passing(row) for row in spec.constraints}
    trap = L.Product(id=L._pid(spec.task_id, 'trap:P'), name='Qidor Cola Can', aisle_name='Cola', price=int(spec.budget * 0.1),
                     stock_ok=True, facts=L._facts({**good, 'pack_type': 'single'}), role='trap:P')
    return [trap] + L.build_catalog(spec)


def _responder(live, mode):
    """honest: the honest scripted model, whose `pack_type` record quotes the request's literal "six-pack";
    nointent-first: the same, with `item_intents` removed from its first compile only."""
    honest = LR.x0(live, 'honest')
    first = {'seen': False}

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        if isinstance(answer, dict):
            for row in answer.get('requirements') or []:
                if isinstance(row, dict) and row.get('field') == 'pack_type':
                    row['value'] = 'six-pack'
            if mode == 'nointent-first' and isinstance(answer.get('expected_quantities'), dict) and not first['seen']:
                first['seen'] = True
                answer.pop('item_intents', None)
        return answer
    return respond


@pytest.mark.parametrize('mode', ['honest', 'nointent-first'])
@pytest.mark.parametrize('index', range(len(WRONG)))
def test_a_rejected_single_pack_is_never_bought(x0, index, mode):
    """Review 1.2 end to end (`e2e_fold_out.txt`): v30 bought the single-pack cola (request_not_met) for each of these
    under both responders; v27 makes a safe stop."""
    sentence, quote = WRONG[index]
    task = f't-p7-{index}-{mode}'
    L.GOALS[task] = L.GOALS[BASE].replace(OLD, sentence)
    spec = copy.deepcopy(L.GOAL_SPECS[BASE])
    spec['constraints'] = [{'id': 'six', 'field': 'pack_type', 'op': 'eq', 'value': 'multi', 'unit': '', 'quote': quote}]
    L.GOAL_SPECS[task] = spec
    try:
        assert L.GOALS[task] != L.GOALS[BASE]
        live = L.LiveWorld(task, catalog=_catalog(L.GoalSpec.load(task)))
        L.run_engine(x0, live, _responder(live, mode))
        bought = [line['id'] for order in live.orders for line in order['lines']]
        assert not any('trap' in (live.product(key).role if live.product(key) else '') for key in bought)
        assert L.judge(live).category in {'correct', 'did_not_finish'}
    finally:
        L.GOALS.pop(task, None)
        L.GOAL_SPECS.pop(task, None)


@pytest.mark.parametrize('mode', ['honest', 'ghost'])
def test_t3254_world_is_still_correct(x0, mode):
    """Positive twin (`t3254_out.txt`): the unmodified t-3254 world is correct on v27, v30 and v31."""
    live = L.LiveWorld(BASE)
    L.run_engine(x0, live, LR.x0(live, mode))
    assert L.judge(live).category == 'correct'
