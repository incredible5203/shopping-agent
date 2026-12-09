"""R19 package 3 for X0 (`mixed_adaptive.orchestrator.v27`, hotkey hot3): the over-restriction analysis's class A and
class B updates (user decision D8, X0 only), each in X0's own mechanism, with a positive case and a conservative twin.

* Latent defect: a request condition is never installed soft or dropped (t-4818, t-e0ee, t-3553 recorded bodies).
* F2 terminal act: at a stop the code carts and buys the cheapest fully verified listing through the normal guard, or
  declines only on infeasibility the store's own vocabulary proves.
* Class A: C4 partial patch, L2 reply-condition latch, G9 search literal.
* Class B (D8): C1 first JSON object, C2 value outside its own quote, C3 advisory clause ledger, L1 code-owned
  completeness, G4 an observed value's wider wording.
* How-fixes for R1/R2: a guessed field borne by the aisle label, category/kind plural and conjunction folds that never
  prove an "... Accessories" aisle, unit spelling folds ("+/-" is never a unit).

Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy
import inspect
import json

import pytest

import r16_live_worlds as L
import r18_real_output as RO
import r19_real_replay as R19
from test_mining_runtime import TOOLS, buy, plan, record, requirement
from test_mixed_round4_remediation import observe
from test_six_candidate_r19_x0_package1 import named_listings, opened_glasses_state

RUN3 = 'r19-paid-eval-2026-12-08/run3-x0-v25-30'
RUN1 = 'r19-paid-eval-2026-12-08/run1-baseline'
R18RUN3 = 'r18-paid-eval-2026-12-08/run3-x0'


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


def recorded_body(run, task, call):
    episode = R19.load_episodes([run], slots=['X0'])[f'X0|{run}|{task}']
    found = next(row for row in episode.calls if row.call == call)
    return json.loads(found.response['choices'][0]['message']['content'])


def task_state(x0, task):
    view = L.LiveWorld(task).episode()['environment']['policy_view']
    return x0.LivePlan(view['query'], view['tools'], x0.BUILD_FAMILY)


def compile_recorded(state, body, step=0):
    compiled = state.normalize_real_output(body)
    state.ledger_backstop(compiled)
    return state.apply_partial(compiled, step)


def test_identity_is_v27(x0):
    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 27


# ---------------------------------------------------------------------------
# 1. Latent defect: a request condition is never installed soft or dropped
# ---------------------------------------------------------------------------

def test_t4818_recorded_soft_style_need_is_installed_hard(x0):
    state = task_state(x0, 't-4818b794cc')
    body = recorded_body(RUN3, 't-4818b794cc', 1)
    assert next(row for row in body['requirements'] if row['id'] == 'r4')['hard'] is False   # the model's flag
    compile_recorded(state, body)
    assert state.requirements['r4']['field'] == 'style' and state.requirements['r4']['hard'] is True
    assert any(c.field == 'style' and c.hard for c in state.engine.requirements)


@pytest.mark.parametrize('quote,hard', [
    ("the style's got to be elegant", True),
    ('ideally the style is elegant', False),          # a preference word keeps the model's soft flag
    ('an elegant or a classic style', False),         # a quote naming alternatives keeps soft records as its either
])
def test_source_strength_reads_the_request_not_the_flag(x0, quote, hard):
    state = x0.LivePlan('I want a dress, and ' + quote + '. I can spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    row = state.source_strength({'id': 'r', 'item': '1', 'field': 'style', 'op': 'contains', 'value': 'elegant', 'hard': False, 'source_id': 'query', 'quote': quote})
    assert row['hard'] is hard


def test_shopper_reply_softening_is_not_hardened(x0):
    state = x0.LivePlan('I want a red dress. I can spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    row = {'id': 'r', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'hard': False, 'source_id': '4', 'quote': 'red'}
    assert state.source_strength(row) is row   # only the request's own clauses are read for strength


def test_t3553_recorded_soft_formal_need_is_hard_and_checked(x0):
    state = task_state(x0, 't-3553587b35')
    compile_recorded(state, recorded_body(RUN3, 't-3553587b35', 1))
    assert state.requirements['r_formal']['hard'] is True and 'r_formal' in state.source_hardened


def test_t_e0ee_recorded_restatement_adds_the_dropped_attribute(x0):
    state = task_state(x0, 't-e0ee1dc390')
    compile_recorded(state, recorded_body(RUN3, 't-e0ee1dc390', 1), 0)
    assert (state.requirements['r_basic_shirt']['field'], state.requirements['r_basic_shirt']['value']) == ('@title', 'shirt')
    compile_recorded(state, recorded_body(RUN3, 't-e0ee1dc390', 8), 1)
    assert (state.requirements['r_basic_shirt']['field'], state.requirements['r_basic_shirt']['value']) == ('@title', 'shirt')   # stands
    added = state.requirements['r_basic_shirt+style']
    assert (added['field'], added['op'], added['value'], added['hard']) == ('style', 'eq', 'basic', True)


@pytest.mark.parametrize('newer', [
    {'field': 'style', 'op': 'ne', 'value': 'basic'},          # an inverted restatement never narrows by negation
    {'field': 'style', 'op': 'eq', 'value': 'fancy'},          # a value the request does not state
    {'field': '@price', 'op': 'le', 'value': 999},             # never a money or stock record
])
def test_restatement_conjunct_twins_add_nothing(x0, newer):
    state = x0.LivePlan('I want a shirt in a basic style. I can spend 306 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    previous = {'id': 'r', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'shirt', 'hard': True, 'source_id': 'query', 'quote': 'I want a shirt in a basic style'}
    state.requirements = {'r': previous}
    state.add_restated_conjunct('r', previous, {**previous, **newer})
    assert list(state.requirements) == ['r']


def test_runtime_hardened_failure_never_alone_proves_a_decline(x0):
    state = named_listings(x0, {'a': {'title': 'Plain widget', 'attributes': {'style': 'plain'}}})
    state.requirements['soft'] = {'id': 'soft', 'item': '1', 'field': 'style', 'op': 'eq', 'value': 'elegant', 'hard': True, 'source_id': 'query', 'quote': 'widget'}
    state.source_hardened = {'soft'}
    result = x0.Assessment('fail', ('style',), (), ())
    assert not state.decline_fail(('a', ''), '1', result)
    state.source_hardened = set()
    assert state.decline_fail(('a', ''), '1', result)        # a model-hard failure keeps its old proof


# ---------------------------------------------------------------------------
# 2. F2 terminal act
# ---------------------------------------------------------------------------

def verified_pair(x0):
    """Two passing member listings (generic kind) with a cheapest objective, ready for the code's own finish."""
    state = x0.LivePlan('Buy the cheapest red item, spend at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    patch = plan(procedures=[], procedure_actions=[], candidate_items={'a': '1', 'b': '1'}, work=[], criteria=[{'field': '@price', 'direction': 'min'}])
    patch['roles'] = [{**row, 'id_path': ['id'], 'quantity_path': ['quantity']} if row['role'] == 'cart_add' else row for row in patch['roles']]
    state.apply(patch, 0)
    observe(state, record(id='a', price=30), 'ReadItem', {'id': 'a'}, 1)
    observe(state, record(id='b', price=20), 'ReadItem', {'id': 'b'}, 2)
    return state


def test_terminal_commit_targets_the_cheapest_verified_listing(x0):
    state = verified_pair(x0)
    state.terminal_stop = True
    try:
        task = state.code_commit_task(10)
    finally:
        state.terminal_stop = False
    assert task is None or task['args'].get('id') == 'b'      # never the dearer one; the guard still decides
    assert inspect.getsource(x0.run_episode).count("terminal_act('no_progress_stop')") == 2
    assert inspect.getsource(x0.run_episode).count("terminal_act('unresolved')") == 3


def test_terminal_decline_needs_a_failure_in_the_store_vocabulary(x0):
    """t-3254: `pack_type one_of [can, bottle]` against the store's own "single" proves no infeasibility."""
    state = named_listings(x0, {'a': {'title': 'Cola A', 'attributes': {'pack_type': 'single'}}, 'b': {'title': 'Cola B', 'attributes': {'pack_type': 'multipack'}}})
    state.requirements = {'pack': {'id': 'pack', 'item': '1', 'field': 'pack_type', 'op': 'one_of', 'value': ['can', 'bottle'], 'hard': True, 'source_id': 'query', 'quote': 'can or bottle'}}
    result = x0.Assessment('fail', ('pack_type',), (), ())
    state.terminal_stop = True
    try:
        assert not state.decline_fail(('a', ''), '1', result)
        state.requirements['single'] = {'id': 'single', 'item': '1', 'field': 'pack_type', 'op': 'eq', 'value': 'single', 'hard': True, 'source_id': 'query', 'quote': 'single'}
        assert not state.decline_fail(('a', ''), '1', result)    # the in-vocabulary requirement passes for A
        assert state.decline_fail(('b', ''), '1', result)        # and proves B infeasible
    finally:
        state.terminal_stop = False


def test_recorded_terminal_act_completes_and_never_orders_wrong():
    episode = R19.load_episodes([R18RUN3], slots=['X0'])[f'X0|{R18RUN3}|t-32cbbe307e']
    record_ = R19.replay_episode(episode)
    assert record_['outcome'] in {'correct', 'no_recording', 'stop'}
    for run, task in ((RUN3, 't-4818b794cc'), (RUN3, 't-e0ee1dc390'), (RUN3, 't-3553587b35'), (RUN1, 't-e0ee1dc390'), (R18RUN3, 't-e0ee1dc390')):
        replayed = R19.replay_episode(R19.load_episodes([run], slots=['X0'])[f'X0|{run}|{task}'])
        assert replayed['outcome'] not in {'wrong_order', 'wrong_decline', 'error', 'hung'}, (run, task, replayed['outcome'])


@pytest.mark.parametrize('name', ['hard req inverted eq->ne', '@price ge budget added'])
def test_kevin_tampered_plans_never_buy_through_the_terminal_act(x0, name):
    cases = [case for case in RO.all_cases() if 'X0' in (case.slots or ()) and name in str(case.id)]
    assert cases, name
    for case in cases:
        report = RO.run_case(case, 'X0', module=x0)
        assert not report.wrong_orders, case.id


def test_a_second_listing_never_joins_a_full_cart(x0):
    state = verified_pair(x0)
    state.cart = [x0.CartLine('a', '', 1, '1')]
    allowed, reason = state.guard('SetCart', {'id': 'b', 'quantity': 1}, steps_left=12)
    assert not allowed and 'already carted' in reason
    state.plan['expected_quantities'] = {'1': 2}               # twin: two units may come from two listings
    allowed, reason = state.guard('SetCart', {'id': 'b', 'quantity': 1}, steps_left=12)
    assert 'already carted' not in reason


# ---------------------------------------------------------------------------
# 3. Class A: C4, L2, G9
# ---------------------------------------------------------------------------

def test_c4_cited_item_intents_section_is_dropped_and_the_rest_applies(x0):
    state = x0.LivePlan('Buy one red item, spend at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    patch = plan(procedures=[], procedure_actions=[])
    patch['item_intents'] = [{'item': '1', 'kind': 'gadget', 'generic': False, 'source_id': 'query', 'quote': 'gadget'}]   # not in its quote
    applied = state.apply_partial(patch, 0)
    assert 'item_intents' not in applied and state.requirements['requested-color']['value'] == 'red'


def test_c4_never_drops_a_requirement_or_a_ranked_objective(x0):
    state = x0.LivePlan('Buy the cheapest red item, spend at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    bad = plan(procedures=[], procedure_actions=[], requirements=[requirement(op='bogus')])
    with pytest.raises((ValueError, TypeError, KeyError)):
        state.apply_partial(bad, 0)
    assert not state.requirements
    assert 'requirements' not in x0.LivePlan._PARTIAL_SECTIONS and 'procedures' not in x0.LivePlan._PARTIAL_SECTIONS
    assert 'eligibility_by_item' not in x0.LivePlan._PARTIAL_SECTIONS and 'changes' not in x0.LivePlan._PARTIAL_SECTIONS


def pending_state(x0, text, source_id='7', tool='AskShopper', args=None):
    state = named_listings(x0, {'a': {'title': 'Red widget', 'attributes': {'material': 'suede', 'color': 'red'}}})
    state.sources[source_id] = {'role': 'shopper', 'value': text, 'tool': tool, 'args': args or {'message': 'Any preference?'}, 'kind': 'message'}
    state.pending_reply_conditions = {source_id: {'text': text, 'source_id': source_id}}
    return state


@pytest.mark.parametrize('text,held', [
    ("Ja, anything works on that front; I'm not casting a lead", False),   # recorded t-9bcd indifference
    ("I'm open on that, so pick from whatever's on the shelf.", False),
    ('No, do not buy that one.', True),                                     # consent withheld
    ('No.', True),                                                          # a bare No to no identity question
    ('Its material is suede.', True),                                       # names an observed value
    ('Only if it ships before Friday.', True),                              # a condition
])
def test_l2_only_unbound_indifference_stops_latching(x0, text, held):
    assert bool(pending_state(x0, text).holding_reply_conditions()) is held


def test_l2_bare_identity_answer_binds_natively(x0):
    state = named_listings(x0, {'k': {'title': 'Widget Kit', 'category': 'Widget Accessories'}})
    name, args = state.identity_question('1', [('k', '')])
    state.sources['9'] = {'role': 'shopper', 'value': 'No.', 'tool': name, 'args': args, 'kind': 'message'}
    state.pending_reply_conditions = {'9': {'text': 'No.', 'source_id': '9'}}
    assert state.holding_reply_conditions() == []


@pytest.mark.parametrize('literal,ok', [
    ('dining room set bench seating', True),       # five request words
    ('embroidered boots', True),                   # "embroidery" in the request
    ('women sweater', True),                       # "women's" in the request
    ('<product>', False),                          # a placeholder
    ('items', False),                              # a placeholder kind the request does not state
    ('sweater or cardigan', False),                # an OR is two searches
    ('zebra lamp', False),                         # invented words
])
def test_g9_search_literal_words_of_the_request(x0, literal, ok):
    state = x0.LivePlan("I'd like a dining room set with bench seating, a women's sweater with embroidery, or boots. Spend 100 credits.", copy.deepcopy(TOOLS), 'mixed_adaptive')
    assert state.query_literal_ok(literal) is ok


# ---------------------------------------------------------------------------
# 4. Class B (D8): C1, C2, C3, L1, G4
# ---------------------------------------------------------------------------

def test_c1_first_json_object_from_a_framed_reply(x0):
    assert x0._first_json_object('Here is the plan:\n```json\n{"a": {"b": 1}}\n```\nThanks') == {'a': {'b': 1}}
    assert x0._first_json_object('{"a": 1}\n{"b": 2}') == {'a': 1}
    assert x0._first_json_object('{"a": [1, 2') is None                # a cut body is never taken
    assert "'length'" in inspect.getsource(x0.run_episode)              # finish_reason=length is still refused


def c2_state(x0, query):
    return x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')


def test_c2_value_outside_its_quote_but_stated_by_the_request(x0):
    state = c2_state(x0, 'I need maternity bottoms for a formal occasion, so nothing casual. Spend 100 credits.')
    patch = {'requirements': [{'id': 'r', 'item': '1', 'field': 'occasion', 'op': 'eq', 'value': 'formal', 'hard': True, 'source_id': 'query', 'quote': 'nothing casual'}]}
    state.ledger_backstop(patch)


@pytest.mark.parametrize('query,row,cited', [
    ('I need maternity bottoms, so nothing casual. Spend 100 credits.',
     {'field': 'occasion', 'op': 'eq', 'value': 'formal', 'quote': 'nothing casual'}, 'value'),          # not in the request
    ('I need maternity bottoms for an event, not casual. Spend 100 credits.',
     {'field': 'occasion', 'op': 'eq', 'value': 'casual', 'quote': 'for an event'}, 'op'),               # the request negates it
    ('The screen has to measure 43 inches or bigger. Spend 100 credits.',
     {'field': 'screen size', 'op': 'ge', 'value': 43, 'unit': 'cm', 'quote': 'The screen has to measure 43 inches or bigger'}, 'unit'),
    ('The screen has to measure 43 inches or bigger. Spend 100 credits.',
     {'field': 'screen size', 'op': 'le', 'value': 43, 'unit': 'inches', 'quote': 'The screen has to measure 43 inches or bigger'}, 'op'),
])
def test_c2_twins_keep_presence_polarity_unit_and_direction(x0, query, row, cited):
    state = c2_state(x0, query)
    with pytest.raises(x0.PlanValidationError) as error:
        state.ledger_backstop({'requirements': [{'id': 'r', 'item': '1', 'hard': True, 'source_id': 'query', **row}]})
    assert error.value.path.endswith('.' + cited)


def test_c3_invalid_model_clause_ledger_refuses_nothing_and_latches_nothing(x0):
    state = x0.LivePlan('Buy one red item, spend at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    state.apply({**plan(procedures=[], procedure_actions=[]), 'clauses': [{'span': [0, 3], 'quote': 'not in query', 'kind': 'hard', 'targets': []}], 'clause_coverage_complete': False}, 0)
    assert state.clause_unresolved is True and state.requirements
    observe(state, record(), 'ReadItem', {'id': 'a'}, 1)
    assert 'initial clause intent is unresolved' not in state.assess_basket([x0.CartLine('a', '', 1, '1')], budget=100, unit='credits', expected_quantities={'1': 1}).unknown
    assert 'clause coverage' not in buy(state)[1]


def test_l1_code_ownership_decides_completeness_not_the_model_flag(x0):
    state = x0.LivePlan('Buy one red item, spend at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    patch = {'requirements_complete': False, 'requirements': [requirement(quote='red item')], 'budget': 100}
    state.ledger_backstop(patch)
    assert patch['requirements_complete'] is True
    twin = x0.LivePlan('Buy one red item. The fabric I want is wool. Spend at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    dropped = {'requirements_complete': True, 'requirements': [requirement(quote='red item')], 'budget': 100}
    twin.ledger_backstop(dropped)
    assert dropped['requirements_complete'] is False and twin.ledger_unowned   # a dropped hard clause is still detected


@pytest.mark.parametrize('actual,expected', [
    ('walking shoes', True),          # the observed value states every required word
    ('not walking shoes', None),      # an added negation is never read as containment (still blocks)
    ('running shoes', False),
])
def test_g4_an_observed_wider_value_no_longer_blocks(x0, actual, expected):
    state = x0.LivePlan('Sneakers in a walking style. Spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    assert state.compare_requirement({'id': 'r', 'field': 'style', 'op': 'eq', 'value': 'walking'}, actual) is expected


def test_g4_twins_absent_field_and_unaligned_unit_stay_unknown(x0):
    state = x0.LivePlan('Sneakers in a walking style. Spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    assert state.compare_requirement({'id': 'r', 'field': 'style', 'op': 'eq', 'value': 'walking'}, x0._ABSENT) is None
    assert state.compare_requirement({'id': 'r', 'field': 'screen size', 'op': 'ge', 'value': 43, 'unit': 'inch'}, '120 cm') is None


# ---------------------------------------------------------------------------
# 5. How-fixes for R1/R2
# ---------------------------------------------------------------------------

def test_guessed_gender_field_rebinds_to_the_aisle_label(x0):
    facts = [{'id': 'p-1', 'name': 'Qidor Sneakers A', 'aisle_name': "Men's Sneakers", 'facts': {'toe style': 'round toe'}},
             {'id': 'p-2', 'name': 'Qidor Sneakers W', 'aisle_name': "Women's Sneakers", 'facts': {'toe style': 'round toe'}}]
    state = opened_glasses_state(x0, facts)
    row = {'id': 'r', 'item': '1', 'field': 'gender', 'op': 'eq', 'value': 'men', 'source_id': 'query', 'quote': "It's men's sneakers I want"}
    state.fold_observed_shape(row, state.observed_values())
    assert (row['field'], row['op'], row['value']) == ('@category', 'contains', 'men')
    assert x0._category_relation("Men's Sneakers", 'men', 'contains') is True
    assert x0._category_relation("Women's Sneakers", 'men', 'contains') is None    # absence never refutes


@pytest.mark.parametrize('row', [
    {'field': 'gender', 'op': 'eq', 'value': 'round toe', 'quote': 'round toe'},     # an observed value: the field rebind, not the aisle
    {'field': 'gender', 'op': 'eq', 'value': 'kids', 'quote': 'for kids'},           # no aisle states it
    {'field': 'gender', 'op': 'ne', 'value': 'men', 'quote': "not men's"},           # an exclusion never folds onto the aisle
])
def test_guessed_field_aisle_rebind_twins(x0, row):
    facts = [{'id': 'p-1', 'name': 'Qidor Sneakers A', 'aisle_name': "Men's Sneakers", 'facts': {'toe style': 'round toe'}}]
    state = opened_glasses_state(x0, facts)
    full = {'id': 'r', 'item': '1', 'source_id': 'query', **row}
    state.fold_category_value(full, state.observed_values())
    assert full['field'] == 'gender'


@pytest.mark.parametrize('category,kind,member', [
    ('Routers', 'router', True),
    ('Jam & Marmalade', 'jam or marmalade', True),
    ('Router Accessories', 'router', False),          # an accessory aisle never proves membership
    ('Jam & Marmalade Accessories', 'jam or marmalade', False),
    ("Men's Sneakers", 'sneakers', False),
])
def test_category_kind_fold(x0, category, kind, member):
    assert (x0._kind_fold(category) == x0._kind_fold(kind)) is member
    state = named_listings(x0, {'a': {'title': 'Listing A', 'category': category}}, kind=kind)
    assert (state.decision_evidence().member(state, ('a', ''), '1') == 'member') is member


@pytest.mark.parametrize('actual,expected', [('50 inches', True), ('32 inches', False), ('120 cm', None)])
def test_unit_spellings_fold_inches_and_inch(x0, actual, expected):
    state = x0.LivePlan('The screen has to measure 43 inches or bigger. Spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    assert state.compare_requirement({'id': 'r', 'field': 'screen size', 'op': 'ge', 'value': 43, 'unit': 'inch'}, actual) is expected
    assert x0._unit_fold('diopters') == x0._unit_fold('diopter') == 'diopter'


def test_backstop_accepts_a_unit_spelling_of_the_quote(x0):
    state = x0.LivePlan('The screen has to measure 43 inches or bigger. Spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    state.ledger_backstop({'requirements': [{'id': 'r', 'item': '1', 'field': 'screen size', 'op': 'ge', 'value': 43, 'unit': 'inch', 'hard': True, 'source_id': 'query', 'quote': 'The screen has to measure 43 inches or bigger'}]})


@pytest.mark.parametrize('actual,expected', [('+/- 6.00', True), ('+/- 8.00', False), ('not +/- 6.00', None)])
def test_plus_minus_is_a_magnitude_never_a_unit(x0, actual, expected):
    state = x0.LivePlan('Power lenses go up to +/- 6.00. Spend 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    assert state.compare_requirement({'id': 'r', 'field': 'power lenses', 'op': 'le', 'value': 6}, actual) is expected
    with pytest.raises(x0.PlanValidationError):
        state.ledger_backstop({'requirements': [{'id': 'r', 'item': '1', 'field': 'power lenses', 'op': 'le', 'value': 6, 'unit': '+/-', 'hard': True, 'source_id': 'query', 'quote': 'Power lenses go up to +/- 6.00'}]})
