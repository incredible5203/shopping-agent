"""R18 M1 (basket frontier, alternate.py) native witnesses for the plan section 1-3 and 6 repairs.

The frozen R18 acceptance (tests/test_six_candidate_r18_multi_acceptance.py) and the shared real-output replay gate
judge behaviour; this file pins M1's own mechanism for each repair (plan section 9, rule 6):

* section 1: the source-owned basket bound, source literal domains (value in quote, unit, polarity, exclusion
  verbs), stated counts, interface roles, selection-bound arguments, the code-side procedure ledger and the
  open-domain gate that keeps an unowned requirement domain from certifying a basket;
* section 2: shape-only normalisation (empty/null slots, unfilled templates, count quantities, unit spelling,
  notes, null references, a budget restated as a predicate), hyphenated step limits and learned record paths;
* section 3: cited same-model repair and its diff projection;
* section 6: query literals, the D.1 boundary finish, D.2 whole-reply literals and D.3 word containment.

Scripted inference only; development evidence, not a held-out evaluation.
"""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro'))

import r16_live_worlds as L  # noqa: E402
import r18_multi_worlds as W  # noqa: E402

M1 = ROOT / 'implementations/multi_optimizer/alternate.py'


def module():
    spec = importlib.util.spec_from_file_location('r18_m1_frontier_backstops', M1)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


M = module()


def go(world, *compiles, **kwargs):
    return W.run('M1', world, W.Responder(world, 'M1', compiles=list(compiles) or None, **kwargs))


def tools(world):
    return [row['function'] for row in world.tools]


def ledger(world, contract):
    return M.FrontierLedger(world.query, world.tools, contract, recover_money=True)


# ---------------------------------------------------------------------------
# Section 2: shape-only normalisation
# ---------------------------------------------------------------------------

def test_shape_unbinds_empty_null_and_unfilled_cells_only():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    W.empty_slots(row)
    W.null_optional(row)
    W.placeholder(row, 'search', 'token_token', '<next-page-token>')
    shaped = M.frontier_contract_shape(row, world.query, tools(world))
    search = next(a for a in shaped['actions'] if a['role'] == 'search')
    detail = next(a for a in shaped['actions'] if a['role'] == 'detail')
    assert 'token_token' not in search['args'] and search['args']['free_search_for'] == row['actions'][0]['args']['free_search_for']
    assert detail['slots'] == {'id': ['chosen_item_id']}
    assert all('cart' not in a and 'scope' not in a or a.get('scope') for a in shaped['actions'] if a['role'] != 'cart_view')
    assert detail['records']['rows'] == []          # a detail record keeps its root


@pytest.mark.parametrize('quantity,expected', [({'value': 1, 'unit': 'unit'}, 1), ({'value': 1, 'unit': 'item'}, 1),
                                               ({'value': 2, 'unit': 'units'}, 2), ({'value': 1, 'unit': 'kg'}, None),
                                               ({'value': 2, 'unit': 'pack'}, None), (3, 3)])
def test_count_quantity_object_is_its_count_only_for_count_units(quantity, expected):
    result = M.count_quantity(copy.deepcopy(quantity))
    assert result == (expected if expected is not None else quantity)


@pytest.mark.parametrize('unit,folded', [('US_cents', 'US cents'), ('US cent', 'US cents'), ('us cents', 'US cents'),
                                         ('cents', 'cents'), ('USD', 'USD'), ('US dollars', 'US dollars')])
def test_budget_unit_spelling_folds_onto_the_request_literal_only(unit, folded):
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    row['budget']['unit'] = unit
    assert M.frontier_contract_shape(row, world.query, tools(world))['budget']['unit'] == folded


def test_paraphrase_notes_leave_unresolved_but_source_quotes_stay():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    quoted = "Only show me what's actually on the shelf"
    row['complete'], row['unresolved'] = False, ['Budget treated as an inclusive upper bound on the total.', quoted]
    shaped = M.frontier_contract_shape(row, world.query, tools(world))
    assert shaped['unresolved'] == [quoted] and shaped['notes'] == ['Budget treated as an inclusive upper bound on the total.']


def test_null_reference_and_budget_restated_as_a_predicate_are_shape():
    world = W.live(W.DINING)
    row = W.honest(world, 'M1')
    row['predicates'][0]['reference'] = {'id': None, 'sku': None, 'field': 'table_feature'}
    budget = row['budget']
    row['predicates'].append({'key': 'cap', 'item': '1', 'field': '@payable_total', 'op': 'le', 'value': budget['value'],
                              'unit': 'US cents', 'hard': True, 'quote': budget['quote']})
    shaped = M.frontier_contract_shape(row, world.query, tools(world))
    assert 'reference' not in shaped['predicates'][0]
    assert [p['key'] for p in shaped['predicates']] == [row['predicates'][0]['key']]


@pytest.mark.parametrize('text,allowed', [("There's a 38-step limit on this.", 38), ('A 5-message cap.', 5)])
def test_hyphenated_count_limit_is_a_ceiling(text, allowed):
    rows = M.source_count_limits(text)
    assert len(rows) == 1 and rows[0]['allowed'] == allowed and rows[0]['strict'] is False


@pytest.mark.parametrize('text', ['No 38-step limit applies.', 'Use a 3-step process.'])
def test_hyphenated_count_without_a_limit_noun_is_not_a_ceiling(text):
    assert M.source_count_limits(text) == []


# ---------------------------------------------------------------------------
# Section 1: source-owned backstops
# ---------------------------------------------------------------------------

def test_dropped_budget_is_recovered_as_the_source_basket_bound():
    world = W.over_budget_only(W.DINING)
    row = W.drop_budget(W.honest(world, 'M1'), form='flat')
    state = ledger(world, row)
    assert state.budget['value'] == world.spec.budget and state.budget['unit'] == 'US cents'
    assert state.budget['strict'] is False and state.budget['source_owned'] is True


def test_dropped_budget_never_orders_over_it():
    world = W.over_budget_only(W.ROUTER)
    W.assert_no_order(go(world, W.edited(lambda r, w, e: W.drop_budget(r, form='flat'))))


@pytest.mark.parametrize('mutate,path', [
    (lambda r: W.tamper_value(r), 'value'),
    (lambda r: W.swap_unit(r), 'value'),
    (lambda r: W.flip_operator(r), 'op'),
])
def test_requirement_literal_backstops_cite_the_failing_cell(mutate, path):
    world = W.live(W.ROUTER)
    row = mutate(W.honest(world, 'M1'))
    with pytest.raises(M.CellDebt) as failure:
        ledger(world, row)
    assert failure.value.path[0] == 'predicates' and failure.value.path[-1] in (path, 'unit')
    assert failure.value.source == row['predicates'][0]['quote']


@pytest.mark.parametrize('quote,value', [('Cross off anything with color black', 'black'), ('rule out leather', 'leather'),
                                         ('skip the red ones', 'red'), ('plastic is a no-go', 'plastic')])
def test_exclusion_verbs_and_rejections_own_a_negative_requirement(quote, value):
    assert M.source_excludes(quote, value)


def test_split_value_and_unit_rejoin_to_the_source_literal():
    rule = {'key': 'v', 'item': '1', 'field': 'input voltage', 'op': 'eq', 'value': 5, 'unit': 'V', 'hard': True,
            'quote': 'the input voltage has to read 5V, nothing else will do'}
    M.source_literal_domain(rule, 0)


@pytest.mark.parametrize('text,count,stated', [('two dining chairs', 2, True), ('a pair of prescription glasses', 2, False),
                                               ('3 rugs', 3, True), ('Routers', 2, False)])
def test_quantity_above_one_must_be_stated(text, count, stated):
    assert M.stated_count(text, count) is stated


@pytest.mark.parametrize('description,purchase', [
    ('Buy everything currently in the trolley. Ends the session.', True),
    ('End the session without buying anything; reason_note is shown to the customer.', False),
    ('Tell the customer nothing fits and end the session.', False),
    ('Place the order for the product in the trolley. Ends the session.', True),
])
def test_purchase_role_needs_an_affirmative_purchase_effect(description, purchase):
    assert M.affirmative_purchase(description) is purchase


def test_decline_tool_labelled_purchase_is_never_a_purchase():
    world = W.live(W.ROUTER)
    row = W.walk_away_purchase(W.honest(world, 'M1'), keep_checkout=False)
    state = ledger(world, row)
    assert state.action('purchase')['tool'] == 'settle_trolley'      # the interface's own affirmative purchase
    assert all(a['role'] != 'purchase' for a in state.actions if a['tool'] == 'walk_away')


def test_omitted_terminal_and_cart_roles_follow_the_interface():
    world = W.live(W.DINING)
    row = W.honest(world, 'M1')
    row['actions'] = [a for a in row['actions'] if a['role'] in ('search', 'detail')]
    row.pop('requires_cart', None)
    state = ledger(world, row)
    roles = {a['role']: a['tool'] for a in state.actions}
    assert roles['purchase'] == 'settle_trolley' and roles['decline'] == 'walk_away' and roles['cart_add'] == 'put_in_trolley'
    assert roles['cart_view'] == 'trolley_contents' and state.plan['requires_cart'] is True


def test_fixed_identity_and_quantity_arguments_bind_to_the_selection():
    world = W.live(W.ROUTER, terminal='direct')
    wrong = next(p for p in world.products if p.role.startswith('eligible_high'))
    row = W.fixed_purchase_args(W.honest(world, 'M1'), {'chosen_item_id': wrong.id, 'how_many': 2}, {})
    purchase = ledger(world, row).action('purchase')
    assert purchase['args'] == {} and purchase['slots'] == {'id': ['chosen_item_id'], 'quantity': ['how_many']}


@pytest.mark.parametrize('query', ['sweatshirt or hoodie', 'walking shoes not black', '<query>', '6.00'])
def test_model_queries_with_alternatives_negations_or_placeholders_fall_back_to_the_source_kind(query):
    world = W.live(W.SNEAKERS)
    row = W.honest(world, 'M1')
    W.action_of(row, 'search')['args']['free_search_for'] = query
    search = ledger(world, row).action('search')
    assert search['args'].get('free_search_for', 'sneakers') == 'sneakers'


@pytest.mark.parametrize('sentence,approval,notice', [
    ('Ask for my approval before you buy anything.', True, False),
    ('Tell me which listing you picked before you check out.', False, True),
    ('Feel free to ask me anything before you buy.', False, False),
])
def test_procedure_sentences_are_read_in_code(sentence, approval, notice):
    assert M.approval_instruction(sentence) is approval and M.selection_notice(sentence) is notice


def test_lost_approval_ledger_gets_a_source_owned_duty():
    world = W.append_sentence(W.live(W.ROUTER), W.APPROVAL)
    row = W.flat(W.honest(world, 'M1'))
    state = ledger(world, row)
    assert state.duties['source:approval']['kind'] == 'approval' and state.duties['source:approval']['source_owned']


@pytest.mark.parametrize('quote', ["Nothing found? Just say so, and don't offer a substitute",
                                   'If nothing fits, tell me and do not offer a substitute'])
def test_decline_rule_is_terminal_never_a_pending_procedure(quote):
    assert M.terminal_decline_rule(quote)


def test_limit_and_decline_rule_restated_as_duties_are_not_procedures():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    W.duty_as_pending(row, L.COMMON_RULES['decline_quote'] + '.', kind='message')
    state = ledger(world, row)
    assert not state.duties and 'restated' in state.restated_procedures


def test_dropped_flat_requirement_with_a_modal_never_orders():
    """The router's dropped 5V clause in a flat contract: the runtime open-domain gate keeps the frontier open."""
    world = W.live(W.ROUTER)
    result = go(world, W.edited(lambda r, w, e: W.drop_condition(r, form='flat')))
    assert not world.orders, W.explain(result)
    assert any(e.get('reason') == 'source requirement domain has no native row' for e in result.events), result.events[-3:]


def test_unowned_requirement_domain_keeps_the_frontier_open():
    world = W.live(W.DINING)
    result = go(world, W.edited(lambda r, w, e: W.drop_condition(r, form='flat')))
    assert not world.orders, W.explain(result)
    assert any(e.get('reason') == 'source requirement domain has no native row' for e in result.events), result.events[-3:]


def test_owned_domains_in_a_flat_contract_still_order():
    W.assert_correct_order(go(W.live(W.GLASSES), W.edited(lambda r, w, e: W.flat(r))))


# ---------------------------------------------------------------------------
# Section 3: cited same-model repair
# ---------------------------------------------------------------------------

def test_placeholder_kind_cites_its_exact_cell_and_quote():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    row['items'][0]['kind'] = 'product'
    with pytest.raises(M.CellDebt) as failure:
        ledger(world, row)
    assert failure.value.path == ['items', 0, 'kind'] and failure.value.value == 'product'
    assert failure.value.source == world.spec.kind_quote


def test_repair_projection_ignores_only_cited_cells():
    world = W.live(W.ROUTER)
    before = W.honest(world, 'M1')
    before['items'][0]['kind'] = 'product'
    fixed = W.honest(world, 'M1')
    dropped = W.drop_condition(W.honest(world, 'M1'), form='flat')
    cited = [['items', 0, 'kind']]
    assert M.repair_projection(fixed, world.query, tools(world), cited) == M.repair_projection(before, world.query, tools(world), cited)
    assert M.repair_projection(dropped, world.query, tools(world), cited) != M.repair_projection(before, world.query, tools(world), cited)


def test_fenced_body_is_not_unwrapped():
    content = '```json\n{"a": 1}\n```'
    envelope = {'choices': [{'message': {'content': content}, 'finish_reason': 'stop'}], 'model': M.InferenceModelPolicy.LIGHT}
    assert M.complete_object_content(envelope)['choices'][0]['message']['content'] == content
    with pytest.raises(ValueError):
        M.InferenceModelPolicy().unpack(envelope, M.InferenceModelPolicy.LIGHT)


# ---------------------------------------------------------------------------
# Section 6: search and final decision
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('text,decision', [('Yes.', True), ('No', False), ('yes!', True), ('Yes, but the cedar one.', None),
                                           ('Sounds good, go for it.', None), ('Yes — include a thank-you card.', None)])
def test_only_a_whole_reply_yes_or_no_is_parsed_in_code(text, decision):
    assert M.whole_reply_decision(text) is decision


@pytest.mark.parametrize('phrase,approved', [('you can order that one', True), ('place the order', True), ('excellent pick', True),
                                             ('go ahead with that', True), ('order it in red', False), ('buy two', False),
                                             ('only if it is cheaper', False)])
def test_approval_speech_is_conversational_only_without_new_content(phrase, approved):
    assert M.approval_act(phrase) is approved


@pytest.mark.parametrize('observed,required,contained', [
    ('navy blue', 'blue', True), ('recycled polyester', 'polyester', True), ('polyester-free blend', 'polyester', False),
    ('non-blue', 'blue', False), ('nickel-free stainless steel', 'nickel-free', True), ('nickel-free', 'nickel', False),
    ('+/- 6.00 or more', '+/- 6.00', False), ('not blue', 'blue', False),
])
def test_d3_word_containment(observed, required, contained):
    assert M.word_containment(observed, required) is contained


@pytest.mark.parametrize('text,required', [("Only buy it if you're sure it's the cheapest one in the shop.", True),
                                           ('Among those that fit, the cheapest one gets the lead role.', False)])
def test_proven_optimality_requirement_is_read_from_the_source(text, required):
    assert M.optimality_required(text) is required


def test_d1_boundary_buys_the_best_verified_fit():
    world = W.finishing_boundary(W.ROUTER)
    result = go(world)
    W.assert_correct_order(result)
    assert any(e.get('event') == 'boundary_finish' for e in result.events)


def test_d1_never_finishes_when_the_request_demands_proven_optimality():
    world = W.append_sentence(W.finishing_boundary(W.ROUTER), W.SURE)
    result = go(world, W.edited(extra={W.SURE: ('objective', ['objective'])}))
    assert not world.orders, W.explain(result)


def test_learned_cart_and_attribute_paths_complete_a_real_haiku_body():
    import r18_real_output as R
    world = W.live(W.DINING)
    call = R.recorded_for('M1', W.DINING, 'multi.compile')[0]
    fixed, _ = R.minimal_fix('M1', world, call.content)
    W.assert_correct_order(go(world, fixed))


# ---------------------------------------------------------------------------
# Wesley R18 regression repairs (notes/six-candidate-r18-remediation/multi/m1-wesley-1.md)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('cell,decision,closed', [("I'm happy", True, True), ('I am happy with that', True, True),
                                                  ("I'm happy", False, False), ('Fantastic', True, False),
                                                  ('Excellent choice', True, False), ('I am vegan', True, False)])
def test_first_person_plain_approval_closes_its_cell_but_a_bare_appraisal_stays_open(cell, decision, closed):
    """A first-person approval act names no listing value; a bare appraisal may, so its withdrawal stays registered."""
    assert (M.selection_cell(cell, decision) is not None) is closed


def test_unit_path_on_the_price_cell_is_unbound_and_the_description_literal_applies():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    for action in row['actions']:
        records = action.get('records') or {}
        if records.get('price'):
            records.pop('unit_literal', None), records.pop('unit_quote', None)
            records['unit'] = list(records['price'])
    shaped = M.frontier_contract_shape(row, world.query, tools(world))
    for action in shaped['actions']:
        records = action.get('records') or {}
        if records.get('price'):
            assert 'unit' not in records and records.get('unit_literal') == 'US cents', records


def test_unit_path_elsewhere_than_the_price_cell_is_kept():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    search = W.action_of(row, 'search')['records']
    search.pop('unit_literal'), search.pop('unit_quote')
    search['unit'] = ['currency']
    shaped = M.frontier_contract_shape(row, world.query, tools(world))
    assert next(a for a in shaped['actions'] if a['role'] == 'search')['records']['unit'] == ['currency']


def test_empty_search_query_is_kept_as_the_unfiltered_listing():
    world = W.live(W.ROUTER)
    row = W.honest(world, 'M1')
    W.action_of(row, 'search')['args']['free_search_for'] = ''
    assert ledger(world, row).action('search')['args']['free_search_for'] == ''


@pytest.mark.parametrize('quote,named', [('capacity at least reference r', True), ('capacity at least the reference', False)])
def test_reference_comparison_needs_its_listing_named_in_the_quote(quote, named):
    rule = {'key': 'capacity', 'item': '1', 'field': 'capacity', 'op': 'ge', 'value': 0, 'unit': '', 'hard': True,
            'quote': quote, 'reference': {'id': 'r', 'sku': '', 'field': 'capacity'}}
    if named:
        assert M.source_literal_domain(rule, 0) is None
    else:
        with pytest.raises(M.CellDebt):
            M.source_literal_domain(rule, 0)
