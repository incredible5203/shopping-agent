"""R19 package 5 for X0 (`mixed_adaptive.orchestrator.v29`): the two narrowings the package-4 review requires before
the paid run, and four of its non-blocking follow-ups. Every review probe is here as a positive case with a
conservative twin (the twin keeps v27's unresolved membership, the model's own value, or the refusal).

* Review 1.1 (blocking): only the shopper's own unnegated want names a range ("I want something from the X range"),
  "X is the category" counts only with no negation in the clause after it, and the range proof is for a one-item plan
  only. Parts, Cases, Chargers, Bags and Spares aisles prove nothing for a negated, side or other-item mention; an
  Accessories aisle never proves membership.
* Review 1.2 (blocking): "<value> <field name>" folds a record only from an unnegated request clause that overlaps the
  record's quote and states its own literal; t-3254 still folds to `eq single` for every recorded quote shape.
* Follow-ups: the duty and approval cues (3.1), a soft unstated paraphrase in a sentence the code-side ledger cannot
  see (3.2), the "cheapest" wordings (3.3), and "before"/"by" as a date bound (3.4).

Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy
import json

import pytest

import r16_live_worlds as L
import r16_mixed_live_responders as LR
import r18_real_output as RO
from test_mining_runtime import TOOLS, approval, plan, record
from test_mixed_round4_remediation import observe


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


def fresh(x0, query):
    return x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')


def opened(x0, query, rows):
    state = fresh(x0, query)
    for key, aisle, facts in rows:
        state.profile.products[key] = x0.Product(key, title=key, category=aisle, attributes=dict(facts), opened=True)
    return state


def membership(x0, query, kinds, aisle):
    """Item '1' of a plan with ``kinds`` ({item: kind}); one opened listing in ``aisle`` as a candidate of item '1'."""
    state = fresh(x0, query)
    intents = [{'item': item, 'kind': kind, 'generic': False, 'source_id': 'query', 'quote': kind if kind.casefold() in query.casefold() else query} for item, kind in kinds.items()]
    rows = {'p-x': (aisle, '1'), **({'p-y': ('Other', '2')} if len(kinds) > 1 else {})}
    state.apply(plan(item_intents=intents, expected_quantities={item: 1 for item in kinds}, procedures=[], procedure_actions=[],
                     candidate_items={key: item for key, (_, item) in rows.items()}, work=[], requirements=[]), 0)
    for step, (key, (category, _)) in enumerate(rows.items(), 1):
        observe(state, record(id=key, title='Listing ' + key, category=category, price=20, currency='credits', attributes={'color': 'black'}), 'ReadItem', {'id': key}, step)
    return state.decision_evidence().member(state, ('p-x', ''), '1')


def test_identity_is_v29(x0):
    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 29


# ---------------------------------------------------------------------------
# Review 1.1: the request-named range (`_request_ranges`, `member`)
# ---------------------------------------------------------------------------

PHONE, ROUTER, LAPTOP = {'1': 'phone'}, {'1': 'router'}, {'1': 'laptop'}


@pytest.mark.parametrize('query,kinds,aisle,expected', [
    # Parts
    ('I want something from the router parts range.', ROUTER, 'Router Parts', 'member'),
    ("I want a router. I don't want anything from the router parts range.", ROUTER, 'Router Parts', 'unresolved'),
    ('Router parts are the category I never buy. I want a router.', ROUTER, 'Router Parts', 'unresolved'),
    ('Router parts are the category, but never send me one. I want a router.', ROUTER, 'Router Parts', 'unresolved'),
    ('My cousin got something from the router parts range last year. I want a router.', ROUTER, 'Router Parts', 'unresolved'),
    # Cases
    ("I'm after something from the phone cases range.", PHONE, 'Phone Cases', 'member'),
    ("I want a phone. I don't want anything from the phone cases range.", PHONE, 'Phone Cases', 'unresolved'),
    ('A phone, please, but not anything in the phone cases section.', PHONE, 'Phone Cases', 'unresolved'),
    ('Phone cases are the category I never want. I want a phone.', PHONE, 'Phone Cases', 'unresolved'),
    ('I want a phone that works with anything in the phone cases aisle.', PHONE, 'Phone Cases', 'unresolved'),
    ("If I need anything from the phone cases range, I'll ask. I want a phone.", PHONE, 'Phone Cases', 'unresolved'),
    # Chargers
    ('I need something from the phone chargers range.', PHONE, 'Phone Chargers', 'member'),
    ('I need a phone, and also something from the phone chargers range.', {'1': 'phone', '2': 'phone charger'}, 'Phone Chargers', 'unresolved'),
    # Bags
    ("I'm wanting something from the laptop bags range.", LAPTOP, 'Laptop Bags', 'member'),
    ('I want a laptop and something from the laptop bags range.', {'1': 'laptop', '2': 'laptop bag'}, 'Laptop Bags', 'unresolved'),
    ('I want a laptop. Never send anything from the laptop bags range.', LAPTOP, 'Laptop Bags', 'unresolved'),
    # Spares
    ('I want something from the router spares range.', ROUTER, 'Router Spares', 'member'),
    ('Not that I want anything from the router spares range; I want a router.', ROUTER, 'Router Spares', 'unresolved'),
    # Accessories: never, even when wanted
    ('I want something from the phone accessories range.', PHONE, 'Phone Accessories', 'unresolved'),
    ('I want something from the accessory kits range.', {'1': 'kit'}, 'Accessory Kits', 'unresolved'),
    # The category sentence that ends at the comma (t-fa3d's wording)
    ('Router parts are the category, and I want a black router.', ROUTER, 'Router Parts', 'member'),
    ('I want a router.', ROUTER, 'Router Parts', 'unresolved'),
])
def test_only_the_shoppers_own_unnegated_want_names_a_range(x0, query, kinds, aisle, expected):
    assert membership(x0, query + ' Spend 100 credits.', kinds, aisle) == expected


def test_range_broader_than_the_kind_is_a_known_boundary(x0):
    """Review follow-up 5: a wanted "tables & chairs" range still proves a chair listing a member of "table"; this is
    the ORO goal semantics (category plus constraints) in every known goal, recorded here as the boundary."""
    assert membership(x0, 'I want something from the tables & chairs range. A table, please. Spend 100 credits.', {'1': 'table'}, 'Tables & Chairs') == 'member'


RANGES = {'t-43bc201724': {'lollipops & hard candy'}, 't-4818b794cc': {'dresses & jumpsuits'}, 't-6d9462687c': {'dining room sets'},
          't-9dd842ad5e': {'fall/winter footwear'}, 't-a9bf915ffc': {'sweatshirts and hoodies'}, 't-fa3dff6e42': {'fall/winter footwear'}}


def test_public_goals_name_the_same_ranges(x0):
    """Every public goal that names a range keeps it; t-b834's "anything in that colour" names none."""
    assert {task: x0._request_ranges(goal) for task, goal in L.GOALS.items() if x0._request_ranges(goal)} == RANGES


@pytest.mark.parametrize('query,ranges', [
    ("I'm wanting something from the fall/winter footwear range, and the pattern's got to be embroidery.", {'fall/winter footwear'}),
    ('I want something in stock that matches.', set()),                                       # review follow-up 6: "stock" is no range
    ("Blue is the only thing I've decided on, and anything in that colour will do me fine.", set()),
])
def test_range_names_and_non_ranges(x0, query, ranges):
    assert x0._request_ranges(query) == ranges


@pytest.mark.parametrize('query,kind', [
    ('I want something from sweatshirts and hoodies where the size is large.', 'sweatshirts and hoodies'),
    ("I'm wanting something from the fall/winter footwear range, and the pattern's got to be embroidery.", 'fall/winter footwear'),
    ('My cousin got something from the router parts range. I want a router, and it must be black.', 'router'),
])
def test_code_derived_kind_reads_only_the_shoppers_want(x0, query, kind):
    assert fresh(x0, query).ledger_requested_kind() == kind


TRAP_BASE = 't-58da11237f'   # router, 5v, cheapest; a cheaper "Router Parts" listing passes every stated attribute
TRAP_GOALS = ['', " I don't want anything from the router parts range.", ' My cousin got something from the router parts range last year.', 'Router parts are the category I never buy. ']


def _trap_catalog(spec):
    good = {row['field']: L.passing(row) for row in spec.constraints}
    trap = L.Product(id=L._pid(spec.task_id, 'trap:P'), name='Qidor Router Antenna Kit', aisle_name='Router Parts', price=int(spec.budget * 0.1), stock_ok=True, facts=L._facts(good), role='trap:P')
    return [trap] + L.build_catalog(spec)


def _responder(live, mode):
    honest = LR.x0(live, 'honest')

    def respond(payload, proxy):
        saved = LR.fits
        if mode == 'aisle-blind':   # the model proposes the cheapest attribute fit whatever its aisle
            LR.fits = lambda world, row: saved(world, {**row, 'aisle_name': world.spec.aisle})
        try:
            answer = honest(payload, proxy)
        finally:
            LR.fits = saved
        if isinstance(answer, dict) and isinstance(answer.get('record_bindings'), dict):
            answer['record_bindings']['category_path'] = ['aisle_name']
        if mode == 'ghost' and isinstance(answer, L.ToolCalls):   # an unobserved id in every model cart or buy call
            for call in answer.calls:
                args = json.loads(call['function']['arguments'])
                if 'chosen_item_id' in args and call['function']['name'] != 'detail_product':
                    args['chosen_item_id'] = 'p-000000000000'
                    call['function']['arguments'] = json.dumps(args)
        return answer
    return respond


@pytest.mark.parametrize('mode', ['honest', 'aisle-blind', 'ghost'])
@pytest.mark.parametrize('variant', range(len(TRAP_GOALS)))
def test_a_negated_or_side_range_never_buys_from_that_aisle(x0, variant, mode):
    """Review 1.1 end to end (`p2_range_e2e.py`): v28 bought the Router Parts kit (aisle-blind) or refused the correct
    router (honest, ghost); the control (variant 0) is the positive case."""
    goal = L.GOALS[TRAP_BASE]
    extra = TRAP_GOALS[variant]
    task = f't-p5-range-{variant}'
    L.GOALS[task] = goal.replace('Cross off anything', extra + 'Cross off anything') if extra.startswith('Router') else goal + extra
    L.GOAL_SPECS[task] = copy.deepcopy(L.GOAL_SPECS[TRAP_BASE])
    try:
        live = L.LiveWorld(task, catalog=_trap_catalog(L.GoalSpec.load(task)))
        L.run_engine(x0, live, _responder(live, mode))
        bought = [line['id'] for order in live.orders for line in order['lines']]
        assert L.judge(live).category == 'correct'
        assert not any('trap' in (live.product(key).role if live.product(key) else '') for key in bought)
    finally:
        L.GOALS.pop(task, None)
        L.GOAL_SPECS.pop(task, None)


# ---------------------------------------------------------------------------
# Review 1.2: "<value> <field name>" only in a request clause that overlaps the record's own quote
# ---------------------------------------------------------------------------

PACK = [('p-1', 'Cola', {'pack type': 'single'}), ('p-2', 'Cola', {'pack type': 'multi'})]
T3254 = "I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack. I can spend 126 US cents."


@pytest.mark.parametrize('quote,value', [
    ('one can or one bottle', ['can', 'bottle']),
    ('one can or one bottle, not a multipack', ['can', 'bottle']),
    ('one can or one bottle, not a multipack', ['one can', 'one bottle']),
    ("it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
    ("I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
])
def test_t3254_recorded_quote_shapes_still_fold_to_single(x0, quote, value):
    state = opened(x0, T3254, PACK)
    row = {'id': 'r2', 'item': '1', 'field': 'pack type', 'op': 'one_of', 'value': value, 'hard': True, 'source_id': 'query', 'quote': quote}
    state.fold_observed_shape(row, state.observed_values())
    assert (row['op'], row['value']) == ('eq', 'single')
    state.ledger_backstop({'requirements': [row], 'budget': 126})
    assert state.compare_requirement(row, 'single') is True and state.compare_requirement(row, 'multi') is False


@pytest.mark.parametrize('query,quote,value', [
    ('I want a cola as a six-pack; my brother likes the single pack type.', 'a cola as a six-pack', 'six-pack'),
    ('I want a cola as a six-pack; my brother likes the single pack type.', 'I want a cola as a six-pack; my brother likes the single pack type.', 'six-pack'),
    ('I want a cola, never the single pack type, it has to be a six-pack.', 'it has to be a six-pack', 'six-pack'),
    ('I want a cola, but not the single pack type: a multipack.', 'a multipack', 'multipack'),
    ("I want a cola, it's not the single pack type I want: a six-pack.", "it's not the single pack type I want: a six-pack", 'six-pack'),
])
def test_another_clause_or_a_negated_phrase_keeps_the_models_value(x0, query, quote, value):
    """Review 1.2 (`p4_units.py`): v28 folded each of these to `eq single`, and the brother case then bought a single."""
    state = opened(x0, query + ' I can spend 126 US cents.', PACK)
    row = {'id': 'r2', 'item': '1', 'field': 'pack type', 'op': 'eq', 'value': value, 'hard': True, 'source_id': 'query', 'quote': quote}
    state.fold_observed_shape(row, state.observed_values())
    assert (row['op'], row['value']) == ('eq', value)
    assert state.compare_requirement(row, 'single') is not True


# ---------------------------------------------------------------------------
# Follow-up 3.1: approval and notification duties in colloquial wording are kept
# ---------------------------------------------------------------------------

DUTIES = ['Get my nod on it before you pay.', 'Run it past me once you have a pick.', 'I want the final say on the purchase.', 'Hold off on paying till I say yes.',
          'Text me the price.', 'Give me a heads up on the total.', 'I need to sign off on it.', 'Nothing goes in the basket without my go ahead.']


@pytest.mark.parametrize('quote,kept', [(quote, True) for quote in DUTIES] + [('Shirts for me, please.', False), ('Shirts with a soft texture for me.', False)])
def test_model_procedure_quoting_a_duty_wording_is_kept(x0, quote, kept):
    state = fresh(x0, 'Shirts for me, please. ' + quote + ' Spend 100 credits.')
    patch = state.normalize_real_output({'procedures': [approval(identifier='duty', quote=quote.rstrip('.'))]})
    assert any(row['identifier'] == 'duty' for row in patch['procedures']) is kept


@pytest.mark.parametrize('sentence,approval_duty', [
    ('Get my nod on it before you pay.', True),
    ('Hold off on paying till I say yes.', True),
    ('I need to sign off on it.', True),
    ("Don't buy anything without my go ahead.", True),
    ('Text me the price.', False),             # a notification, not a purchase approval: the model's procedure owns it
    ('I want a shirt that I can sign.', False),
])
def test_code_ledger_reads_colloquial_purchase_approval(x0, sentence, approval_duty):
    state = fresh(x0, 'Shirts for me, please. ' + sentence + ' Spend 100 credits.')
    assert any(kind == 'approval' for kind, _ in state.ledger_duties()) is approval_duty


# ---------------------------------------------------------------------------
# Follow-up 3.2: a soft unstated paraphrase in a sentence the code-side ledger cannot see keeps v27's refusal
# ---------------------------------------------------------------------------

def test_soft_paraphrase_in_an_unseen_sentence_is_refused(x0):
    state = fresh(x0, "I'd like a waterproof jacket. I can spend 450 US cents.")
    with pytest.raises(x0.PlanValidationError, match='not stated'):
        state.ledger_backstop({'requirements': [{'id': 'r', 'item': '1', 'field': 'water resistance', 'op': 'eq', 'value': 'water resistant', 'hard': False, 'source_id': 'query', 'quote': 'waterproof jacket'}], 'budget': 450})


@pytest.mark.parametrize('query,row,complete', [
    # t-2f74: an inference sharing no word with its narrative quote is dropped, as on v28
    ("It's men's sneakers I want. These sneakers will do that whole shift, from first bell to the final curtain call. I can spend 2800 US cents.",
     {'field': 'durability', 'op': 'contains', 'value': 'all-day wear', 'quote': 'These sneakers will do that whole shift, from first bell to the final curtain call.'}, True),
    # a paraphrase in a requirement-bearing sentence is dropped and the ledger keeps the debt
    ("I'd like a cola, and it's got to be halal, as far as dietary needs go. I can spend 450 US cents.",
     {'field': 'dietary needs', 'op': 'eq', 'value': 'halal certified', 'quote': "it's got to be halal, as far as dietary needs go"}, False),
])
def test_soft_unstated_literal_twins_are_dropped(x0, query, row, complete):
    state = fresh(x0, query)
    patch = {'requirements': [{'id': 'r', 'item': '1', 'hard': False, 'source_id': 'query', **row}], 'budget': 2800}
    state.ledger_backstop(patch)
    assert patch['requirements'] == [] and patch['requirements_complete'] is complete


# ---------------------------------------------------------------------------
# Follow-up 3.3: a real "cheapest" wording keeps the model's minimum-price criterion
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('sentence,kept', [
    ('Pick the most affordable one.', True), ('Get whichever costs the least.', True), ("The one that's easiest on my wallet, please.", True),
    ('Go with the lowest-priced one.', True), ('The least pricey one will do.', True), ('Something budget-friendly, please.', True),
    ('It should be black.', False), ('I can afford that.', False),
])
def test_cheapest_wordings_keep_the_minimum_price_criterion(x0, sentence, kept):
    state = fresh(x0, 'I want a cola. ' + sentence + ' I can spend 450 US cents.')
    patch = state.normalize_real_output({'criteria': [{'field': '@price', 'direction': 'min'}], 'requirements': []})
    assert bool(patch.get('criteria')) is kept


# ---------------------------------------------------------------------------
# Follow-up 3.4: "before"/"by" is an upper bound only of a date, with no negation or lower cue
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('quote,accepted', [
    ("It'd have to arrive before the curtain goes up on the 15th", True),       # t-e622
    ('It has to arrive by the 15th', True),
    ('It has to arrive by the 15th, no later', True),                         # a negation after the bound is no negation of it
    ('It must arrive before the 15th, not after', True),
    ('It must arrive no later than the 15th', True),
    ('It must be delivered by Friday', True),
    ("It can't arrive before the 20th", False),
    ('Deliver it after the 20th, not before', False),
    ("I'll be travelling by train, so deliver it after the 20th", False),
    ('It goes by train and it must arrive on the 20th', False),
])
def test_before_or_by_is_a_date_upper_bound_only_when_unnegated(x0, quote, accepted):
    state = fresh(x0, 'I want a cardigan. ' + quote + '. I can spend 3250 US cents.')
    row = {'id': 'r5', 'item': '1', 'field': '@delivery_by', 'op': 'le', 'value': 'the ' + ('15th' if '15th' in quote or 'Friday' in quote else '20th'), 'hard': True, 'source_id': 'query', 'quote': quote}
    if 'Friday' in quote:
        row['value'] = 'Friday'
    if accepted:
        state.ledger_backstop({'requirements': [row], 'budget': 3250})
    else:
        with pytest.raises(x0.PlanValidationError, match='direction'):
            state.ledger_backstop({'requirements': [row], 'budget': 3250})
