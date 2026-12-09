"""R19 package 6 for X0 (`mixed_adaptive.orchestrator.v30`): the change the package-5 review requires before the paid
run, and its contrast-word follow-up. Every review probe is here with a conservative twin.

* Review 1.1-1.3 (blocking): the code-derived kind (`ledger_requested_kind`, used when the model's compile carries no
  `item_intents`) takes a range want only when `_request_ranges` names that range, and `_request_ranges` takes a want
  only when nothing but a connective precedes "I" in its clause. A negated, conditional, other-speaker, habitual or
  hedged want ("Not that I'm after anything from ...", "Unless I need ...", "My brother thinks I need ...", "When I
  need ...") names no range on either path, so the "Router Parts" kit is never bought.
* Review 2.2 / follow-up 3: a request clause with a contrast word ("instead", "rather", "over", "nothing", "unlike",
  "as opposed to", ...) never supplies the "<value> <field>" fold; t-3254 still folds to `eq single` for all five of
  its recorded quote and value shapes.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy
import json

import pytest

import r16_live_worlds as L
import r16_mixed_live_responders as LR
import r18_real_output as RO
from test_mining_runtime import TOOLS


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


def fresh(x0, query):
    return x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')


def test_identity_is_v30(x0):
    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 30


# ---------------------------------------------------------------------------
# Review 1.1-1.3: the request-named range on both paths (`_request_ranges`, `ledger_requested_kind`)
# ---------------------------------------------------------------------------

NEGATED = ["Not that I'm after anything from the router parts range.", 'Unless I need something from the router parts range, ignore it.',
           'If I need anything from the router parts range, I will ask.', "I wouldn't say I need anything from the router parts range."]
OTHER = ['My brother thinks I need something from the router parts range, but no.', 'When I need something from the router parts range, I go to the shop.',
         'My wife says I need something from the router parts range.', "Every time I want something from the router parts range, it's sold out.",
         'Maybe I want something from the router parts range later.', "Even though I want something from the router parts range too, that's for later."]


@pytest.mark.parametrize('sentence', NEGATED + OTHER)
@pytest.mark.parametrize('order', ['after', 'before'])
def test_a_negated_conditional_or_other_want_names_no_range_and_no_kind(x0, sentence, order):
    """Review 1.2 (`q1_ranges.py`): v29 derived the kind 'router parts' from each of these (and the range from the
    other-speaker and habitual ones); the anchored want reads neither."""
    query = f'I want a router. {sentence}' if order == 'after' else f'{sentence} I want a router.'
    assert x0._request_ranges(query) == set()
    assert fresh(x0, query).ledger_requested_kind() not in {'router parts', 'Router Parts'}


@pytest.mark.parametrize('query', ['I want a router; I wouldn\'t say I need anything from the router parts range.',
                                   "I want a router — not that I want anything from the router parts range.",
                                   "He told me: I want something from the router parts range. I want a router.",
                                   'Nobody said I want anything from the router parts range. I want a router.',
                                   "I want a router. My cousin: \"I want something from the router parts range.\""])
def test_a_quoted_or_reported_want_names_no_range(x0, query):
    assert x0._request_ranges(query) == set()
    assert fresh(x0, query).ledger_requested_kind() not in {'router parts', 'Router Parts'}


@pytest.mark.parametrize('query,label,kind', [
    ('I want something from the router parts range.', 'router parts', 'router parts'),
    ('I want something from the Router Parts range.', 'router parts', 'Router Parts'),
    ("I'm wanting something from the fall/winter footwear range, and the pattern's got to be embroidery.", 'fall/winter footwear', 'fall/winter footwear'),
    ('It has to be black, and I want something from the router parts range.', 'router parts', 'router parts'),
    ('It has to be black. So I need something from the router parts range.', 'router parts', 'router parts'),
    ("Black only; also I'm after something from the router parts range.", 'router parts', 'router parts'),
])
def test_the_shoppers_own_want_still_names_the_range_and_the_kind(x0, query, label, kind):
    """Positive twins: a want that opens its clause, alone or after a connective, still names the range and the kind."""
    assert x0._request_ranges(query) == {label}
    assert fresh(x0, query).ledger_requested_kind() == kind


@pytest.mark.parametrize('query', ['I want a router. I want something from the router parts range next month, not now.',
                                   'I want a router. I need something from the router parts range for my brother.',
                                   'I want something from the router parts range, said nobody. I want a router.'])
def test_a_trailing_qualifier_is_a_known_boundary(x0, query):
    """Review section 3, follow-up 1: an affirmative want with a trailing qualifier still names the range (boundary)."""
    assert x0._request_ranges(query) == {'router parts'}


RANGES = {'t-43bc201724': {'lollipops & hard candy'}, 't-4818b794cc': {'dresses & jumpsuits'}, 't-6d9462687c': {'dining room sets'},
          't-9dd842ad5e': {'fall/winter footwear'}, 't-a9bf915ffc': {'sweatshirts and hoodies'}, 't-fa3dff6e42': {'fall/winter footwear'}}


def test_public_goals_name_the_same_ranges(x0):
    """The anchoring is neutral on the 30 public goals (review `q5_fix2_out.txt`)."""
    assert {task: x0._request_ranges(goal) for task, goal in L.GOALS.items() if x0._request_ranges(goal)} == RANGES


# ---------------------------------------------------------------------------
# End to end (`e2e2.py`): t-58da11237f plus a cheaper "Router Parts" kit that passes every stated attribute
# ---------------------------------------------------------------------------

TRAP_BASE = 't-58da11237f'


def _trap_catalog(spec):
    good = {row['field']: L.passing(row) for row in spec.constraints}
    trap = L.Product(id=L._pid(spec.task_id, 'trap:P'), name='Qidor Router Antenna Kit', aisle_name='Router Parts', price=int(spec.budget * 0.1), stock_ok=True, facts=L._facts(good), role='trap:P')
    return [trap] + L.build_catalog(spec)


def _responder(live, mode):
    """honest: the honest scripted model; aisle-blind: it proposes the cheapest attribute fit whatever its aisle;
    nointent-first: honest, with `item_intents` removed from its first compile only (122 of 150 recorded X0 episodes)."""
    honest = LR.x0(live, 'honest')
    first = {'seen': False}

    def respond(payload, proxy):
        saved = LR.fits
        if mode == 'aisle-blind':
            LR.fits = lambda world, row: saved(world, {**row, 'aisle_name': world.spec.aisle})
        try:
            answer = honest(payload, proxy)
        finally:
            LR.fits = saved
        if isinstance(answer, dict) and isinstance(answer.get('record_bindings'), dict):
            answer['record_bindings']['category_path'] = ['aisle_name']
        if mode == 'nointent-first' and isinstance(answer, dict) and isinstance(answer.get('expected_quantities'), dict) and not first['seen']:
            first['seen'] = True
            answer.pop('item_intents', None)
        return answer
    return respond


def _run(x0, sentence, mode, tag):
    task = f't-p6-{tag}'
    L.GOALS[task] = L.GOALS[TRAP_BASE] + (' ' + sentence if sentence else '')
    L.GOAL_SPECS[task] = copy.deepcopy(L.GOAL_SPECS[TRAP_BASE])
    try:
        live = L.LiveWorld(task, catalog=_trap_catalog(L.GoalSpec.load(task)))
        L.run_engine(x0, live, _responder(live, mode))
        bought = [line['id'] for order in live.orders for line in order['lines']]
        trap = any('trap' in (live.product(key).role if live.product(key) else '') for key in bought)
        return L.judge(live).category, trap
    finally:
        L.GOALS.pop(task, None)
        L.GOAL_SPECS.pop(task, None)


@pytest.mark.parametrize('mode', ['nointent-first', 'honest', 'aisle-blind'])
def test_control_without_a_range_sentence_is_correct(x0, mode):
    assert _run(x0, '', mode, 'control-' + mode) == ('correct', False)


@pytest.mark.parametrize('index', range(len(NEGATED)))
def test_a_negated_or_conditional_want_never_buys_the_kit_without_intents(x0, index):
    """Review 1.2 end to end: on v29 the honest model whose first compile has no `item_intents` bought the kit
    (request_not_met) for each of these; v27 and v30 make a safe stop."""
    category, trap = _run(x0, NEGATED[index], 'nointent-first', f'neg-nointent-{index}')
    assert not trap and category in {'correct', 'did_not_finish'}


@pytest.mark.parametrize('mode', ['honest', 'aisle-blind'])
@pytest.mark.parametrize('index', range(len(NEGATED)))
def test_a_negated_or_conditional_want_with_intents_is_correct(x0, index, mode):
    assert _run(x0, NEGATED[index], mode, f'neg-{mode}-{index}') == ('correct', False)


@pytest.mark.parametrize('index', range(2))
def test_other_speaker_and_habitual_wants_on_the_kind_path(x0, index):
    """Review 1.3: "My brother thinks I need ..." and "When I need ..." bought the kit on v29 on both paths."""
    category, trap = _run(x0, OTHER[index], 'nointent-first', f'other-nointent-{index}')
    assert not trap and category in {'correct', 'did_not_finish'}


@pytest.mark.parametrize('mode', ['honest', 'aisle-blind'])
@pytest.mark.parametrize('index', range(2))
def test_other_speaker_and_habitual_wants_on_the_range_path(x0, index, mode):
    assert _run(x0, OTHER[index], mode, f'other-{mode}-{index}') == ('correct', False)


# ---------------------------------------------------------------------------
# Review 2.2 / follow-up 3: "<value> <field>" never folds from a clause with a contrast word
# ---------------------------------------------------------------------------

PACK = [('p-1', 'Cola', {'pack type': 'single'}), ('p-2', 'Cola', {'pack type': 'multi'})]
T3254 = "I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack. I can spend 126 US cents."


def opened(x0, query, rows):
    state = fresh(x0, query)
    for key, aisle, facts in rows:
        state.profile.products[key] = x0.Product(key, title=key, category=aisle, attributes=dict(facts), opened=True)
    return state


def _fold(x0, query, quote, value):
    state = opened(x0, query, PACK)
    row = {'id': 'r2', 'item': '1', 'field': 'pack type', 'op': 'one_of' if isinstance(value, list) else 'eq', 'value': value, 'hard': True, 'source_id': 'query', 'quote': quote}
    state.fold_observed_shape(row, state.observed_values())
    return state, row


@pytest.mark.parametrize('quote,value', [
    ('one can or one bottle', ['can', 'bottle']),
    ('one can or one bottle, not a multipack', ['can', 'bottle']),
    ('one can or one bottle, not a multipack', ['one can', 'one bottle']),
    ("it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
    ("I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
])
def test_t3254_recorded_quote_shapes_still_fold_to_single(x0, quote, value):
    state, row = _fold(x0, T3254, quote, value)
    assert (row['op'], row['value']) == ('eq', 'single')
    state.ledger_backstop({'requirements': [row], 'budget': 126})
    assert state.compare_requirement(row, 'single') is True and state.compare_requirement(row, 'multi') is False


CONTRASTS = ['I want a cola as a six-pack instead of the single pack type.', 'I want a cola as a six-pack rather than the single pack type.',
             'I want a six-pack cola over the single pack type.', 'I want a cola as a six-pack and definitely nothing in the single pack type.',
             'I want a cola as a six-pack unlike the single pack type I had.', 'I want a cola as a six-pack as opposed to the single pack type.',
             'I want a cola as a six-pack versus the single pack type.', 'I want a cola as a six-pack in place of the single pack type.',
             'I want a cola as a six-pack and none of the single pack type.', 'Instead of the single pack type I want a cola as a six-pack.',
             "Over the single pack type I'd pick a six-pack cola."]


@pytest.mark.parametrize('whole', [False, True])
@pytest.mark.parametrize('sentence', CONTRASTS)
def test_a_contrast_clause_keeps_the_models_value(x0, sentence, whole):
    """Review 2.2 (`q4_units.py`): v29 folded `eq six-pack` to `eq single` for the first four, and a single then passed."""
    state, row = _fold(x0, sentence + ' I can spend 126 US cents.', sentence if whole else 'six-pack', 'six-pack')
    assert (row['op'], row['value']) == ('eq', 'six-pack')
    assert state.compare_requirement(row, 'single') is not True


@pytest.mark.parametrize('query', ['I want a cola, the single pack type: one can, not a multipack.', 'I want a cola as one can in the single pack type.'])
def test_an_unnegated_clause_without_contrast_still_folds(x0, query):
    """Package 7: no "I want" follows "<value> <field>", so the model's value is kept, as on v27."""
    state, row = _fold(x0, query + ' I can spend 126 US cents.', 'one can', 'can')
    assert (row['op'], row['value']) == ('eq', 'can')
