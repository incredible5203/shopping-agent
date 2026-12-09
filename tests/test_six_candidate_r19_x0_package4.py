"""R19 package 4 for X0 (`mixed_adaptive.orchestrator.v28`): the causes of the twelve paid run-6 failures that are safe
within decision D8, and the six follow-ups of the package-3 review, each with a positive case and a conservative twin.

* Run 6 causes: a guessed field restated on the observed field (t-108f, t-fc0b); an empty quantity map, a plural
  kind phrase and a wildcard-free single item (t-19e6); a cart SKU slot that is the id slot (t-e0ee); `@stock gt 0`,
  a model-soft record of an unstated literal and an unstated minimum-price criterion (t-2f74); a request quote that
  states no duty is no procedure (t-4c41, review 5); the aisle's plural in a category containment (t-a38a); the
  range named by "something from ..." (t-a9bf); a whole aisle label as a guessed field and the range the request
  names (t-43bc, t-fa3d); a value the request states beside the field's name (t-3254); a named kind flagged generic
  (t-fa3d); an ordering of an observed time literal and "before" as a date bound (t-e622, review 6).
* Review follow-ups: C2 cross-clause swap (1), C3 uncovered exclusion (2), the kind fold's "and" (3), the repair brief
  cites the failed row by id (4).

Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy

import pytest

import r16_live_worlds as L
import r18_real_output as RO
import r19_real_replay as R19
from test_mining_runtime import TOOLS, approval, plan, record, requirement
from test_mixed_round4_remediation import observe

RUN6 = 'r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30'


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


def fresh(x0, query):
    return x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')


def opened(x0, query, rows):
    """A state whose profile holds opened listings (id, aisle, facts) without any plan."""
    state = fresh(x0, query)
    for row in rows:
        state.profile.products[row['id']] = x0.Product(row['id'], title=row.get('name', row['id']), category=row.get('aisle', ''), attributes=dict(row['facts']), opened=True)
    return state


def listings(x0, query, kind, rows, **intent):
    """Opened listings (category and facts) under one compiled item of ``kind``."""
    state = fresh(x0, query)
    state.apply(plan(item_intents=[{'item': '1', 'kind': kind, 'generic': False, 'source_id': 'query', 'quote': kind, **intent}], procedures=[], procedure_actions=[],
                     candidate_items={key: '1' for key in rows}, work=[], requirements=[]), 0)
    for step, (key, (category, facts)) in enumerate(rows.items(), 1):
        observe(state, record(id=key, title='Listing ' + key, category=category, price=20, currency='credits', attributes=facts), 'ReadItem', {'id': key}, step)
    return state


def member(state, key):
    return state.decision_evidence().member(state, (key, ''), '1')


def test_identity_is_v28(x0):
    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 28


# ---------------------------------------------------------------------------
# t-108f, t-fc0b: a guessed field restated on the observed field that holds the quote's literal
# ---------------------------------------------------------------------------

COLA = {'p-1': ('Cola', {'dietary_needs': 'halal', 'certificate': 'halal'}), 'p-2': ('Cola', {'dietary_needs': 'not halal', 'certificate': 'none'})}   # two holders: no value-holder rebind


@pytest.mark.parametrize('previous,newer,rebound', [
    ({'field': 'dietary', 'op': 'contains', 'value': 'halal'}, {'field': 'dietary_needs', 'op': 'eq', 'value': 'halal'}, True),
    ({'field': 'dietary', 'op': 'contains', 'value': 'halal'}, {'field': 'diet_needs', 'op': 'eq', 'value': 'halal'}, False),     # field not observed
    ({'field': 'religion', 'op': 'contains', 'value': 'halal'}, {'field': 'dietary_needs', 'op': 'eq', 'value': 'halal'}, False),  # no shared name word
    ({'field': 'dietary', 'op': 'contains', 'value': 'halal'}, {'field': 'dietary_needs', 'op': 'eq', 'value': 'not halal'}, False),  # not the quote's literal
])
def test_guessed_field_restated_on_the_observed_field(x0, previous, newer, rebound):
    state = listings(x0, "I'd like a cola, and it's got to be halal. Spend 100 credits.", 'cola', COLA)
    base = {'id': 'r2', 'item': '1', 'hard': True, 'source_id': 'query', 'quote': "it's got to be halal"}
    assert state.field_rebind('r2', {**base, **previous}, {**base, **newer}) is rebound


def test_fc0b_power_restatement_rebinds_and_the_negated_value_fails(x0):
    rows = {'p-1': ('Prescription glasses', {'power lenses': '+/- 6.00'}), 'p-2': ('Prescription glasses', {'power lenses': 'not +/- 6.00'})}
    state = listings(x0, 'I want glasses where the power lenses go up to +/- 6.00. Spend 100 credits.', 'glasses', rows)
    base = {'id': 'r_power', 'item': '1', 'hard': True, 'source_id': 'query', 'quote': 'the power lenses go up to +/- 6.00'}
    newer = {**base, 'field': 'power lenses', 'op': 'eq', 'value': '+/- 6.00'}
    assert state.field_rebind('r_power', {**base, 'field': 'power_max_abs', 'op': 'le', 'value': 6.0}, newer)
    assert state.compare_requirement(newer, '+/- 6.00') is True and state.compare_requirement(newer, 'not +/- 6.00') is False


@pytest.mark.parametrize('quote,rebound', [('I want a solid table base', True), ('I want it solid', False)])
def test_t6d94_placeholder_field_rebinds_when_the_quote_names_the_observed_field(x0, quote, rebound):
    state = listings(x0, 'I want a dining room set. ' + quote + '. Spend 100 credits.', 'dining room set', {'a': ('Dining Room Sets', {'table base': 'solid', 'top': 'solid'})})
    base = {'id': 'r_base', 'item': '1', 'hard': True, 'source_id': 'query', 'quote': quote}
    assert state.field_rebind('r_base', {**base, 'field': 'unobserved', 'op': 'contains', 'value': 'solid'}, {**base, 'field': 'table base', 'op': 'eq', 'value': 'solid'}) is rebound


@pytest.mark.parametrize('facts,field', [({'color': 'brown', 'fit': 'regular'}, 'color'), ({'color': 'brown', 'trim': 'brown'}, 'colour')])
def test_installed_guessed_field_omitted_by_a_compact_patch_is_rebound(x0, facts, field):
    """t-b47d: an installed `colour eq brown` the later compiles never restate is rebound to the one observed holder."""
    state = listings(x0, "I'd like a brown cardigan. Brown is the colour that counts here. Spend 100 credits.", 'cardigan', {'a': ('Cardigans', facts)})
    state.requirements['r_brown'] = {'id': 'r_brown', 'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'brown', 'hard': True, 'source_id': 'query', 'quote': 'Brown is the colour that counts here.'}
    rows = {row['id']: row for row in state.normalize_real_output({'requirements': []})['requirements']}
    assert rows.get('r_brown', state.requirements['r_brown'])['field'] == field


def test_installed_guessed_gender_folded_onto_the_aisle_is_kept(x0):
    """t-b47d: `gender eq women` folds to `@category contains women`; a kind naming "women's" does not turn that fold
    into the category rule that would drop it, while a model's own kind row still is the category rule."""
    query = "I'd like a brown women's sweater or cardigan, please. Spend 100 credits."
    state = listings(x0, query, "women's sweater or cardigan", {'a': ("Women's Sweaters and Cardigans", {'color': 'brown'})})
    state.requirements['r_women'] = {'id': 'r_women', 'item': '1', 'field': 'gender', 'op': 'eq', 'value': 'women', 'hard': True, 'source_id': 'query', 'quote': query.split('.')[0] + '.'}
    patch = state.normalize_real_output({'requirements': [{'id': 'r_kind', 'item': '1', 'field': '@category', 'op': 'contains', 'value': 'sweater', 'hard': True, 'source_id': 'query', 'quote': "women's sweater or cardigan"}]})
    rows = {row['id']: (row['field'], row['op']) for row in patch['requirements']}
    assert rows == {'r_women': ('@category', 'contains')}


@pytest.mark.parametrize('field,values,folded', [
    ('category', ["women's sweaters", "women's cardigans"], True),
    ('category', ['sweater', 'cardigan'], True),
    ('category', ['sweater', 'jumper'], False),          # a value no opened aisle carries
    ('style', ['sweater', 'cardigan'], False),           # not a category field
])
def test_guessed_category_one_of_folds_onto_aisle_words(x0, field, values, folded):
    rows = [{'id': 'p-1', 'aisle': "Women's Sweaters and Cardigans", 'facts': {'fit': 'regular'}}]
    state = opened(x0, "I'll start with women's sweaters and cardigans, in a regular fit.", rows)
    row = {'id': 'r_kind', 'item': '1', 'field': field, 'op': 'one_of', 'value': values, 'source_id': 'query', 'quote': "women's sweaters and cardigans"}
    state.fold_observed_shape(row, state.observed_values())
    assert (row['field'] == '@category') is folded
    if folded:
        assert x0._category_relation("Women's Sweaters and Cardigans", values, 'one_of') is True
        assert x0._category_relation('Cardigans', ["women's sweaters"], 'one_of') is None      # absence never refutes


# ---------------------------------------------------------------------------
# t-19e6: an empty quantity map is no rule; a plural kind phrase is the quote's kind
# ---------------------------------------------------------------------------

def test_empty_quantity_map_states_no_rule(x0):
    state = fresh(x0, "It's multipacks and sharing bags I want. I can spend 260 US cents.")
    first = state.normalize_real_output({'expected_quantities': {}, 'requirements': []})
    assert 'expected_quantities' not in first
    twin = state.normalize_real_output({'expected_quantities': {'multipack': 1}, 'requirements': []})
    assert twin['expected_quantities'] == {'multipack': 1}


def test_kind_phrase_folds_plural_but_not_other_words(x0):
    query = "It's multipacks and sharing bags I want. I can spend 260 US cents."
    state = fresh(x0, query)
    state.apply(plan(expected_quantities={'1': 1}, item_intents=[{'item': '1', 'kind': 'multipack', 'generic': False, 'source_id': 'query', 'quote': "It's multipacks and sharing bags I want"}], procedures=[], procedure_actions=[], requirements=[]), 0)
    assert state.decision_evidence().intents['1']['kind'] == 'multipack'
    twin = fresh(x0, query)
    with pytest.raises(ValueError, match='kind'):
        twin.apply(plan(expected_quantities={'1': 1}, item_intents=[{'item': '1', 'kind': 'crisps', 'generic': False, 'source_id': 'query', 'quote': "It's multipacks and sharing bags I want"}], procedures=[], procedure_actions=[], requirements=[]), 0)


# ---------------------------------------------------------------------------
# t-e0ee: a cart SKU slot that is the id slot names no variant
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('sku_path,kept', [(['id'], False), (['variant'], True)])
def test_cart_sku_slot_equal_to_the_id_slot_is_unbound(x0, sku_path, kept):
    state = fresh(x0, 'Buy one red item, spend at most 100 credits.')
    patch = state.normalize_real_output({'cart_projection': {'source_id': '7', 'path': ['lines'], 'id_path': ['id'], 'sku_path': sku_path, 'quantity_path': ['quantity']}})
    assert ('sku_path' in patch['cart_projection']) is kept


# ---------------------------------------------------------------------------
# t-2f74: `@stock gt 0`, a model-soft unstated literal, an unstated minimum-price criterion
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('op,value,folded', [('gt', 0, True), ('ge', 1, True), ('gt', 1, False)])
def test_stock_gt_zero_is_the_boolean_stock_requirement(x0, op, value, folded):
    state = fresh(x0, "Only show me what's actually on the shelf. Spend 100 credits.")
    rows = state.normalize_real_output({'requirements': [{'id': 's', 'item': '1', 'field': '@stock', 'op': op, 'value': value, 'hard': True, 'source_id': 'query', 'quote': "Only show me what's actually on the shelf."}]})['requirements']
    assert ((rows[0]['op'], rows[0]['value']) == ('eq', True)) is folded


SNEAKERS = "It's men's sneakers I want. These sneakers will do that whole shift, from first bell to the final curtain call. I can spend 2800 US cents."


def test_model_soft_record_of_an_unstated_literal_is_dropped(x0):
    state = fresh(x0, SNEAKERS)
    patch = {'requirements': [{'id': 'r_durability', 'item': '1', 'field': 'durability', 'op': 'contains', 'value': 'all-day wear', 'hard': False, 'source_id': 'query',
                               'quote': 'These sneakers will do that whole shift, from first bell to the final curtain call.'}], 'budget': 2800}
    state.ledger_backstop(patch)
    assert patch['requirements'] == []


def test_unstated_literal_twins_hard_is_refused_and_soft_stated_is_kept_hard(x0):
    state = fresh(x0, SNEAKERS)
    with pytest.raises(x0.PlanValidationError, match='not stated'):
        state.ledger_backstop({'requirements': [{'id': 'r', 'item': '1', 'field': 'durability', 'op': 'contains', 'value': 'all-day wear', 'hard': True, 'source_id': 'query',
                                                 'quote': 'These sneakers will do that whole shift, from first bell to the final curtain call.'}]})
    patch = {'requirements': [{'id': 'g', 'item': '1', 'field': 'gender', 'op': 'eq', 'value': 'men', 'hard': False, 'source_id': 'query', 'quote': "It's men's sneakers I want"}], 'budget': 2800}
    state.ledger_backstop(patch)
    assert [(row['id'], row['hard']) for row in patch['requirements']] == [('g', True)]


@pytest.mark.parametrize('query,kept', [(SNEAKERS, False), ('Among those that fit, the cheapest one gets the lead role. ' + SNEAKERS, True)])
def test_unstated_minimum_price_criterion_is_never_installed(x0, query, kept):
    state = fresh(x0, query)
    patch = state.normalize_real_output({'criteria': [{'field': '@price', 'direction': 'min'}], 'requirements': []})
    assert bool(patch.get('criteria')) is kept


# ---------------------------------------------------------------------------
# t-4c41 (review follow-up 5): a request quote that states no duty is no procedure
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('quote,kept', [('Shirts for me, please', False), ('Ask for approval before buying', True), ('Tell me which one you picked', True)])
def test_procedure_needs_a_duty_in_its_request_quote(x0, quote, kept):
    state = fresh(x0, 'Shirts for me, please. Ask for approval before buying. Tell me which one you picked.')
    patch = state.normalize_real_output({'procedures': [approval(identifier='purchase_approval', quote=quote)]})
    assert any(row['identifier'] == 'purchase_approval' for row in patch['procedures']) is kept


def test_code_ledger_still_owns_an_approval_sentence(x0):
    state = fresh(x0, 'Shirts for me, please. Ask for my approval before you buy anything. Spend 100 credits.')
    assert ('approval', 'Ask for my approval before you buy anything.') in state.ledger_duties()


# ---------------------------------------------------------------------------
# t-a38a: the aisle's plural in a one-word category containment
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('aisle,expected', [("Women's Sweaters and Cardigans", True), ('Cardigans', None), ("Men's Sneakers", None)])
def test_category_containment_folds_the_aisle_plural(x0, aisle, expected):
    assert x0._category_relation(aisle, 'sweater', 'contains') is expected


# ---------------------------------------------------------------------------
# t-a9bf: "something from <range>" names the range, never "something"
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('query,kind', [
    ('I want something from sweatshirts and hoodies where the size is large.', 'sweatshirts and hoodies'),
    ('I want something from the lollipops & hard candy range, and the packaging type should be a jar.', 'lollipops & hard candy'),
    ('I want a router, and it must be black.', 'router'),
])
def test_requested_kind_of_something_from_a_range(x0, query, kind):
    assert fresh(x0, query).ledger_requested_kind() == kind


# ---------------------------------------------------------------------------
# t-43bc, t-fa3d: a whole aisle label held by a guessed field; the range the request names proves membership
# ---------------------------------------------------------------------------

CANDY = [{'id': 'p-1', 'aisle': 'Lollipops & Hard Candy', 'facts': {'packaging type': 'jar'}}, {'id': 'p-2', 'aisle': 'Lollipops & Hard Candy Accessories', 'facts': {'packaging type': 'jar'}}]


@pytest.mark.parametrize('value,folded', [('lollipops & hard candy', ('@category', 'eq')), ('hard candy jars', ('category', 'eq'))])
def test_guessed_field_holding_a_whole_aisle_label(x0, value, folded):
    state = opened(x0, 'I want something from the lollipops & hard candy range. I want hard candy jars.', CANDY)
    row = {'id': 'r', 'item': '1', 'field': 'category', 'op': 'eq', 'value': value, 'source_id': 'query', 'quote': 'I want something from the lollipops & hard candy range' if '&' in value else 'I want hard candy jars'}
    state.fold_observed_shape(row, state.observed_values())
    assert (row['field'], row['op']) == folded
    assert x0._category_relation('Lollipops & Hard Candy Accessories', 'lollipops & hard candy', 'eq') is None


@pytest.mark.parametrize('query,aisle,kind,expected', [
    ('I want something from the lollipops & hard candy range.', 'Lollipops & Hard Candy', 'lollipops', 'member'),
    ('Fall/winter footwear is the category, and I want slip-on only.', 'Fall/Winter Footwear', 'footwear', 'member'),
    ('I want something from the lollipops & hard candy accessories range.', 'Lollipops & Hard Candy Accessories', 'lollipops', 'unresolved'),   # never an Accessories aisle
    ('I want lollipops from the shop.', 'Lollipops & Hard Candy', 'lollipops', 'unresolved'),       # the request names no range
    ('I want something from the lollipops & hard candy range, gummy bears.', 'Lollipops & Hard Candy', 'gummy bears', 'unresolved'),  # a kind outside the label
])
def test_range_the_request_names_proves_membership(x0, query, aisle, kind, expected):
    state = listings(x0, query + ' Spend 100 credits.', kind, {'a': (aisle, {'color': 'red'})})
    assert member(state, 'a') == expected


def test_range_membership_checks_qualifiers(x0):
    query = 'Fall/winter footwear is the category, and I want slip-on only. Spend 100 credits.'
    rows = {'a': ('Fall/Winter Footwear', {'closure': 'slip-on'}), 'b': ('Fall/Winter Footwear', {'closure': 'laces'})}
    state = listings(x0, query, 'footwear', rows, qualifiers={'closure': 'slip-on', 'season': 'fall/winter'})
    assert [member(state, key) for key in 'ab'] == ['member', 'unresolved']


# ---------------------------------------------------------------------------
# t-3254: the request names the field with one observed value
# ---------------------------------------------------------------------------

PACK = [{'id': 'p-1', 'aisle': 'Cola', 'facts': {'pack type': 'single'}}, {'id': 'p-2', 'aisle': 'Cola', 'facts': {'pack type': 'not single'}}]


@pytest.mark.parametrize('query,value', [
    ("I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack.", ['can', 'bottle']),
    ('I want a cola: one can or one bottle, not a multipack.', ['can', 'bottle']),     # the request does not name the field's value
])
def test_value_stated_beside_the_field_name(x0, query, value):
    state = opened(x0, query, PACK)
    row = {'id': 'r2', 'item': '1', 'field': 'pack type', 'op': 'one_of', 'value': ['can', 'bottle'], 'source_id': 'query', 'quote': 'one can or one bottle, not a multipack'}
    state.fold_observed_shape(row, state.observed_values())
    assert row['value'] == value and (row['op'] == 'eq') is (value == 'single')


def test_t3254_folded_value_passes_the_backstop_and_refuses_the_wrong_listing(x0):
    state = opened(x0, "I want a cola, and it's the single pack type I want: one can or one bottle, not a multipack. I can spend 126 US cents.", PACK)
    row = {'id': 'r2', 'item': '1', 'field': 'pack type', 'op': 'eq', 'value': 'single', 'hard': True, 'source_id': 'query', 'quote': 'one can or one bottle, not a multipack'}
    state.ledger_backstop({'requirements': [row], 'budget': 126})
    assert state.compare_requirement(row, 'single') is True and state.compare_requirement(row, 'not single') is False


# ---------------------------------------------------------------------------
# t-fa3d: a named kind flagged generic is not generic; membership still needs proof
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('kind,generic', [('footwear', False), ('item', True)])
def test_named_kind_is_never_generic(x0, kind, generic):
    state = fresh(x0, 'Buy one footwear item, spend at most 100 credits.')
    state.apply(plan(item_intents=[{'item': '1', 'kind': kind, 'generic': True, 'source_id': 'query', 'quote': kind}], procedures=[], procedure_actions=[], requirements=[]), 0)
    assert state.decision_evidence().intents['1']['generic'] is generic


# ---------------------------------------------------------------------------
# t-e622 (review follow-up 6): "before" is a date bound; an ordering of an observed time literal is that literal
# ---------------------------------------------------------------------------

E622 = "I want a cardigan. It'd have to arrive before the curtain goes up on the 15th. I can spend 3250 US cents."


@pytest.mark.parametrize('field,refused', [('@delivery_by', False), ('arrives_by', False), ('screen size', True)])
def test_before_is_an_upper_bound_only_for_a_date_field(x0, field, refused):
    state = fresh(x0, E622)
    row = {'id': 'r5', 'item': '1', 'field': field, 'op': 'le', 'value': 'before the 15th', 'hard': True, 'source_id': 'query', 'quote': "it'd have to arrive before the curtain goes up on the 15th"}
    if refused:
        with pytest.raises(x0.PlanValidationError, match='direction'):
            state.ledger_backstop({'requirements': [row], 'budget': 3250})
    else:
        state.ledger_backstop({'requirements': [row], 'budget': 3250})


def test_ordering_of_an_observed_time_literal_is_that_literal(x0):
    rows = [{'id': 'p-1', 'aisle': 'Cardigans', 'facts': {'arrives_by': 'before the 15th'}}, {'id': 'p-2', 'aisle': 'Cardigans', 'facts': {'arrives_by': 'not before the 15th'}}]
    state = opened(x0, E622, rows)
    row = {'id': 'r5', 'item': '1', 'field': '@delivery_by', 'op': 'le', 'value': 'before the 15th', 'source_id': 'query', 'quote': "it'd have to arrive before the curtain goes up on the 15th"}
    state.fold_observed_shape(row, state.observed_values())
    assert (row['field'], row['op']) == ('arrives_by', 'eq') and 'r5' in state.source_hardened   # never alone a decline proof
    assert state.compare_requirement(row, 'not before the 15th') is False
    number = {'id': 'r6', 'item': '1', 'field': 'weight', 'op': 'le', 'value': 5, 'source_id': 'query', 'quote': 'at most 5'}
    state.fold_observed_shape(number, state.observed_values())
    assert (number['field'], number['op']) == ('weight', 'le')


# ---------------------------------------------------------------------------
# Review follow-up 4: the repair brief cites the failed row by its id
# ---------------------------------------------------------------------------

def test_repair_brief_cites_the_row_by_id(x0):
    raw = {'requirements': [{'id': 'r1', 'field': '@category'}, {'id': 'r3', 'field': 'material', 'quote': 'polyester'}, {'id': 'r5', 'field': '@delivery_by', 'quote': 'before the 15th'}]}
    error = x0.PlanValidationError('requirements[1].op', 'the comparison direction is not the source relation', 'the operator the quote states')
    error.cited_id = 'r5'
    brief = x0._repair_brief({'error': error, 'parsed': raw})
    assert brief['value']['id'] == 'r5' and brief['field'] == 'requirements[2].op' and brief['source_span'] == 'before the 15th'
    plain = x0.PlanValidationError('requirements[1].op', 'the comparison direction is not the source relation', 'the operator the quote states')
    assert x0._repair_brief({'error': plain, 'parsed': raw})['value']['id'] == 'r3'   # without an id the index stands


# ---------------------------------------------------------------------------
# Review follow-up 1: C2 refuses a cross-clause swap when the quote states a competing value
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('query,rows', [
    ('Buy one size 10 item for me, my wife wears size 8, spend at most 100 credits.', [{'field': 'size', 'value': 8, 'quote': 'size 10 item'}]),
    ('Buy one red item for me, my old one was green, spend at most 100 credits.',
     [{'id': 'keep', 'field': 'color', 'value': 'red', 'quote': 'red item'}, {'field': 'color', 'value': 'green', 'quote': 'red item'}]),
])
def test_c2_cross_clause_swap_is_refused(x0, query, rows):
    with pytest.raises(x0.PlanValidationError, match='states another value'):
        fresh(x0, query).ledger_backstop({'requirements': [requirement(**row) for row in rows]})


@pytest.mark.parametrize('query,row', [
    ('Buy one red item for me, my old one was green, spend at most 100 credits.', {'value': 'green', 'quote': 'Buy one'}),   # the quote states nothing
    ('Buy one red item, spend at most 100 credits.', {'value': 'red', 'quote': 'Buy one'}),                                  # the request states it
])
def test_c2_value_outside_a_quote_stating_no_rival_is_still_accepted(x0, query, row):
    fresh(x0, query).ledger_backstop({'requirements': [requirement(**row)]})


# ---------------------------------------------------------------------------
# Review follow-up 2: C3, an uncovered exclusion sentence stays a debt of the code-side ledger
# ---------------------------------------------------------------------------

STRIPED = 'Buy one red item. Do not choose striped.'


def test_c3_uncovered_exclusion_blocks_until_represented(x0):
    state = fresh(x0, STRIPED)
    state.apply({**plan(procedures=[], procedure_actions=[], requirements=[requirement(quote='red item')]), 'clauses': [{'span': [0, 17], 'quote': 'Buy one red item.', 'kind': 'hard', 'targets': ['requested-color']}]}, 0)
    assert not state.clauses and state.plan['requirements_complete'] is False
    patch = {'requirements': [requirement(quote='red item')], 'budget': 100}
    state.ledger_backstop(patch)
    assert patch['requirements_complete'] is False and state.ledger_unowned == ['Do not choose striped.']
    owned = {'requirements': [requirement(quote='red item'), requirement(id='no-stripes', field='pattern', op='ne', value='striped', quote='Do not choose striped')], 'budget': 100}
    state.ledger_backstop(owned)
    assert owned['requirements_complete'] is True


def test_c3_uncovered_stock_or_context_sentences_are_not_debts(x0):
    state = fresh(x0, "Buy one red item. I don't want anything that's still waiting in the wings. He's not fussy.")
    state.apply({**plan(procedures=[], procedure_actions=[], requirements=[requirement(quote='red item')]), 'clauses': [{'span': [0, 17], 'quote': 'Buy one red item.', 'kind': 'hard', 'targets': ['requested-color']}]}, 0)
    assert not state.clauses and state.plan['requirements_complete'] is True


# ---------------------------------------------------------------------------
# Review follow-up 3: a kind's own "and" is a set unless it copies the aisle
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('aisle,kind,expected', [
    ('Sweatshirts and Hoodies', 'sweatshirts and hoodies', 'member'),
    ('Sweatshirts and Hoodies', 'sweatshirt or hoodie', 'member'),
    ('Jam & Marmalade', 'jam or marmalade', 'member'),
    ('Tables & Chairs', 'table and chairs', 'unresolved'),
    ('Router Accessories', 'router', 'unresolved'),
])
def test_kind_fold_reads_a_kinds_and_as_a_set(x0, aisle, kind, expected):
    state = listings(x0, 'Buy one ' + kind + ', spend at most 100 credits.', kind, {'a': (aisle, {'color': 'red'})})
    assert member(state, 'a') == expected


# ---------------------------------------------------------------------------
# Recorded run-6 episodes on these bytes: completions that the recording still serves, and never a wrong order
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('task', ['t-43bc201724', 't-a38af7fbd2', 't-a9bf915ffc'])
def test_recorded_run6_failure_now_completes(task):
    episode = R19.load_episodes([RUN6], slots=['X0'])[f'X0|{RUN6}|{task}']
    assert R19.replay_episode(episode)['outcome'] == 'correct'


@pytest.mark.parametrize('task', ['t-108fbf1075', 't-2f74bb051d', 't-3254025544', 't-e622afe641', 't-fa3dff6e42', 't-fc0b16b797'])
def test_recorded_run6_divergence_never_orders_wrong(task):
    episode = R19.load_episodes([RUN6], slots=['X0'])[f'X0|{RUN6}|{task}']
    record_ = R19.replay_episode(episode)
    assert record_['outcome'] in {'correct', 'no_recording', 'stop'}, record_['outcome']
    assert L.LiveWorld(task).spec.kind
