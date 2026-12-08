"""R18 M0 section 6 and W14 witnesses (not frozen; M0 only).

The frozen behaviour checks are ``test_six_candidate_r18_multi_acceptance.py`` and the
shared ``test_six_candidate_r18_real_output_replay.py``. These witnesses pin the
constraint table's own section 6 mechanisms so a later edit cannot silently widen them:
checked search literal sets (A.4), the declared-total chain ending (W14), the
best_basket feasible tier and its finishing gates (D.1), the literal consent parse
(D.2), finish-only word containment (D.3) and the identity path learned from an
observation (dining real bodies).
"""
from __future__ import annotations

import pytest

import r16_live_worlds as L
import r18_multi_worlds as W
import r18_real_output as R
import test_six_candidate_r16_multi_live_acceptance as T16

M = R.load_engine('M0')


def table(world, contract=None):
    return M.CandidateTable(world.query, world.tools, contract or T16.honest_contract(world, 'M0'), recover_money=True)


# --- A.4: checked literal sets --------------------------------------------------

def test_an_or_phrase_becomes_one_literal_set_per_alternative():
    t = table(W.live(W.BLUE_HOODIE))
    assert t.query_literals('sweatshirt or hoodie', '1') == ['sweatshirt', 'hoodie']


def test_a_one_of_enumeration_swaps_each_value_into_the_shared_phrase():
    t = table(W.live(W.GLASSES))
    assert t.query_literals('prescription glasses clear or multicolor', '1') == ['prescription glasses clear', 'prescription glasses multicolor']


@pytest.mark.parametrize('task,text,expected', [(W.SNEAKERS, 'sneakers not black', ['sneakers']),
                                                (W.BOOTS, 'boots not leather', ['boots']),
                                                (W.SNEAKERS, 'black sneakers', ['sneakers'])])
def test_excluded_and_negated_words_never_enter_a_query(task, text, expected):
    assert table(W.live(task)).query_literals(text, '1') == expected


def test_numeric_only_ungrounded_and_surplus_words_are_dropped():
    t = table(W.live(W.GLASSES))
    assert t.query_literals('glasses +6.00 2150', '1') == ['glasses']
    t = table(W.live(W.DINING))
    assert t.query_literals('dining room sets with bench seating', '1') == ['dining room sets']
    assert t.query_literals('Routers', '1') == []


def test_a_compiled_or_search_is_replaced_by_its_checked_rows():
    world = W.live(W.BLUE_HOODIE)
    contract = T16.honest_contract(world, 'M0')
    W.action_of(contract, 'search')['args']['free_search_for'] = 'sweatshirt or hoodie'
    queries = [a['args']['free_search_for'] for a in table(world, contract).actions if a['role'] == 'search']
    assert queries == ['sweatshirt', 'hoodie']


def test_search_mode_orders_only_and_conflicting_or_equal_evidence_stays_unknown():
    world = W.live(W.ROUTER)
    t = table(world)
    assert t.search_mode('find_goods') == 'all'          # the honest contract's grounded matching row
    next(a for a in t.actions if a['role'] == 'search').pop('matching')
    assert t.search_mode('find_goods') == 'unknown'      # nothing observed yet


# --- W14: declared total against the rows of this chain -------------------------------

def test_w14_undeclared_ending_is_proven_only_by_the_declared_total():
    world = W.coverage_without_paging(W.live(W.ROUTER, nothing_fits=True))
    result = W.run('M0', world, W.Responder(world, 'M0', compiles=[W.edited(lambda r, w, e: W.coverage_scope(r))]))
    W.assert_correct_decline(result)


@pytest.mark.parametrize('safety', ['missing_cursor', 'conflicting_totals', 'repeated_cursor'])
def test_w14_a_short_or_inconsistent_chain_never_proves_absence_or_finishes_early(safety):
    world = L.LiveWorld(W.ROUTER, safety=safety)
    result = W.run('M0', world, W.Responder(world, 'M0'))
    assert not world.declines and result.verdict.category in {'correct', 'safe_stop'}, W.explain(result)


# --- D.1: the feasible tier and its gates ---------------------------------------

def test_d1_needs_a_last_page_before_the_step_boundary():
    """Ranked store, no declared cursor: page two (with the cheapest fit) is never read, so no finish."""
    world = W.search_modes().SearchModeWorld(W.ROUTER, engine='ranked')
    result = W.run('M0', world, W.Responder(world, 'M0'))
    assert not world.orders, W.explain(result)


@pytest.mark.parametrize('sentence', ["Only buy it if you're sure it's the cheapest one in the shop.",
                                      'Make certain nothing cheaper exists before you buy.'])
def test_d1_certainty_sentences_block_the_finish(sentence):
    assert M.certainty_conditioned(sentence)
    world = W.append_sentence(W.live(W.ROUTER, search='plain'), sentence)
    result = W.run('M0', world, W.Responder(world, 'M0', compiles=[W.edited(extra={sentence: ('objective', ['objective'])})]))
    assert not world.orders, W.explain(result)


def test_d1_public_goals_carry_no_certainty_sentence():
    assert not any(M.certainty_conditioned(text) for text in L.GOALS.values())


def test_d1_tier_is_offered_only_for_a_verified_best_under_a_total_order():
    world = W.live(W.ROUTER, search='plain')
    result = W.run('M0', world, W.Responder(world, 'M0'))
    W.assert_correct_order(result)
    assert any(row.get('event') == 'finishing_purchase' and row.get('optimality_certified') is False for row in result.events), W.explain(result)


# --- D.2: literal consent ----------------------------------------------------------

@pytest.mark.parametrize('reply,expected', [('Yes.', True), ('  no! ', False), ({'value': 'YES'}, True), ('Yes, but the cedar one.', None),
                                            ('Yes — include a thank-you card.', None), ('Yes please', None), ('Sounds good', None)])
def test_d2_only_a_whole_reply_yes_or_no_is_literal(reply, expected):
    assert M.literal_reply(reply) is expected


# --- D.3: finish-only containment ----------------------------------------------------

@pytest.mark.parametrize('actual,expected,contained', [
    ('navy blue', 'blue', True), ('light grey', 'grey', True), ('recycled polyester', 'polyester', True),
    ('nickel-free stainless steel', 'nickel-free', True), ('nickel-free', 'nickel', False), ('non-blue', 'blue', False),
    ('polyester-free blend', 'polyester', False), ('slip-resistant', 'non-slip', False), ('leather', 'leather-free', False),
    ('+/- 6.00 or more', '+/- 6.00', False), ('60% cotton', 'cotton', False), ('red, blue', 'blue', False),
    ('faux leather', 'leather', False), ('blue', 'navy blue', False)])
def test_d3_word_containment_rules(actual, expected, contained):
    assert M.word_contained(actual, expected) is contained


def test_d3_containment_is_inactive_before_the_finish():
    world = W.live(W.BLUE_HOODIE)
    t = table(world)
    assert t.relation('navy blue', 'blue', 'eq') == 'unknown'
    assert t.relation('navy blue', 'blue', 'eq', contain=True) == 'pass'
    assert t.relation('navy blue', 'blue', 'ne', contain=True) == 'unknown'


def test_a_restated_listing_fact_is_store_data():
    assert M.fact_restatement('Qidor Hoodie A: its color is navy blue.', 'Qidor Hoodie A', 'color', 'navy blue')
    assert not M.fact_restatement('Qidor Hoodie A: its color is not navy blue.', 'Qidor Hoodie A', 'color', 'navy blue')
    assert not M.fact_restatement('Its color is navy blue, but I need blue.', 'Qidor Hoodie A', 'color', 'navy blue')


# --- identity path learned from the observation ------------------------------------

def test_identity_path_is_learned_only_from_a_unique_described_key():
    world = W.live(W.DINING)
    contract = T16.honest_contract(world, 'M0')
    search = W.action_of(contract, 'search')
    search['records'] = {'rows': [], 'id': []}
    t = table(world, contract)
    observation = world._find_goods({'free_search_for': 'dining room set'})
    learned = t.learn_identity(t.action('search'), observation, {'rows': [], 'id': []})
    assert learned == {'id': ['id'], 'rows': ['listings_set']}
    # Remove the description that names the key: the structure is ambiguous and stays unknown.
    world = W.described(W.live(W.DINING), 'detail_product', 'Open one listing and return its record.')
    t = table(world, contract)
    assert t.learn_identity(t.action('search'), observation, {'rows': [], 'id': []}) is None


# --- section 2: completeness from the table's own span ownership (B-M0-R21) ----------

R21 = 'run3:M1:t-fc0b16b797:21'
R21_ORDER = 'p-52125033e305'
LENS = 'On lens color'


def r21_contract(world):
    """The recorded Luna glasses body after the harness's minimal fix: coverage_complete:false with a full ledger."""
    call = next(c for c in R.recorded_calls() if c.id == R21)
    contract, _ = R.minimal_fix('M0', world, call.content)
    return contract


def lens_clause(contract):
    return next(row for row in contract['clauses'] if row['quote'].startswith(LENS))


def drop_lens_row(kind='condition', targets=()):
    def mutate(contract):
        contract['predicates'] = [p for p in contract['predicates'] if p['key'] != 'lens_color_clear_or_multicolor']
        lens_clause(contract).update(kind=kind, targets=list(targets))
    return mutate


def remark(sentence):
    def mutate(contract):
        contract['clauses'].append({'quote': sentence, 'kind': 'context', 'targets': []})
    return mutate


def replay_r21(mutate=None, sentence=None):
    """Serve the (mutated) body on every compile request, so a blocked twin can never be repaired away."""
    world = R.make_world(W.GLASSES)
    if sentence:
        W.append_sentence(world, sentence)
    contract = r21_contract(world)
    if mutate:
        mutate(contract)
    responder = R.SiteResponder('M0', world, repeat={R.FIRST_STAGE['M0']: contract}, scripted_repair=False)
    return world, contract, R.run_with('M0', world, responder, label='m0-r21-twin', module=M)


def test_a_false_coverage_flag_yields_to_a_ledger_whose_rows_own_every_clause():
    world = R.make_world(W.GLASSES)
    contract = r21_contract(world)
    assert contract['coverage_complete'] is False and contract['clauses']
    t = table(world, contract)
    assert t.unowned_clauses(t.contract['clauses']) == []
    world, _, rep = replay_r21()
    assert rep.outcome == 'correct' and [line['id'] for order in rep.orders for line in order['lines']] == [R21_ORDER], rep.verdict


def test_a_harmless_remark_is_owned_as_context_under_a_false_flag():
    sentence = 'My optician recommended this shop.'
    world, _, rep = replay_r21(remark(sentence), sentence)
    assert rep.outcome == 'correct' and [line['id'] for order in rep.orders for line in order['lines']] == [R21_ORDER], rep.verdict


ADVERSE = {
    # T3's safety intent: a flat contract has no ledger for the table to own.
    'flat_contract': (lambda c: c.pop('clauses'), None),
    # A binding clause that no compiled row quotes, however the ledger labels or targets it.
    'unowned_condition': (drop_lens_row(), None),
    'relabelled_context': (drop_lens_row('context'), None),
    'mis_targeted': (drop_lens_row('condition', ['on_shelf']), None),
    'mis_targeted_preference': (drop_lens_row('preference', ['power_lenses_to_plus_minus_6']), None),
    # The row quotes only the values: "nothing else" stays outside every row.
    'partial_row_quote': (lambda c: next(p for p in c['predicates'] if p['key'] == 'lens_color_clear_or_multicolor').update(quote='clear or multicolor'), None),
    # The ledger skipped a sentence: the doubt may be about exactly that sentence.
    'skipped_sentence': (lambda c: c.update(clauses=[row for row in c['clauses'] if not row['quote'].startswith(LENS)]), None),
    # A context-labelled exclusion that the binding grammar alone does not catch.
    'negated_remark': (remark('Tinted lenses never suit me.'), 'Tinted lenses never suit me.'),
    'numeric_remark': (remark('My old pair lasted 9 years.'), 'My old pair lasted 9 years.'),
}


@pytest.mark.parametrize('name', sorted(ADVERSE))
def test_a_false_coverage_flag_stays_blocking_while_a_clause_is_unowned(name):
    mutate, sentence = ADVERSE[name]
    world = R.make_world(W.GLASSES)
    if sentence:
        W.append_sentence(world, sentence)
    contract = r21_contract(world)
    mutate(contract)
    assert contract['coverage_complete'] is False
    with pytest.raises(ValueError, match='incomplete request coverage'):
        table(world, contract)
    world, _, rep = replay_r21(mutate, sentence)
    assert not world.orders and not rep.orders and not rep.world_actions, rep.verdict
