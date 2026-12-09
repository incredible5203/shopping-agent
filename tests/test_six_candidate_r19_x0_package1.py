"""R19 package 1 for X0, the dialogue and evidence orchestrator (`mixed_adaptive.orchestrator.v25`, hotkey hot3).

Own cases for the package (R19 plan section 4.1), beside the frozen MIXED acceptance and the R19 real-output gate:

* P1 (decision D1): after Haiku's own cited repair fails, the cited repair goes to Luna with the previous contract and
  the exact cited path; an echoed request envelope or a one-record patch is merged as a patch onto the locked sections;
  Sonnet is never the first fallback; the spend guard and Sonnet's 2500-token cap stay.
* P3 (decisions D2 and D7): a value every live candidate shares is asked only from spare messages, after separating
  questions; one field is asked once whatever the item label; the actor's own free-form message counts against the
  messages approval and decisive identity questions need; one identity question may name up to three listings, each
  bound to its own answer; an identity question does not restate a qualifier the listing's own record states.
* P2: real shapes measured on the recorded responses (runtime page chain against a model's coverage flag and a
  re-spelled kind, a stated category against the bound category, the one field rebind for a guessed flag and an unmet
  title containment, the request's own message limit, whole indifference to the actor's own question).
* P4: the code-owned commit is bounded.
* P6: the v23 plural generic kind (C4) in the release chain; R1 and R3 are covered by
  `test_six_candidate_r18_mixed_x0_release1.py`.

Every positive case has a twin that keeps the conservative outcome. Offline: no network, no paid inference.
"""
from __future__ import annotations

import copy
import json

import pytest

import r16_live_worlds as L
import r18_mixed_worlds as M
import r18_real_output as RO
import r19_real_replay as R19
from test_mining_runtime import TOOLS, plan, record, requirement
from test_mixed_round4_remediation import observe


@pytest.fixture(scope='module')
def x0():
    return RO.load_engine('X0')


def run_honest(task, hook=None, **world):
    live = RO.make_world(task, **world)
    site = RO.SiteResponder('X0', live, scripted_repair=False, hook=hook)
    result = RO.run_engine(RO.load_engine('X0'), live, site, slot='X0')
    return live, result


def planner_requests(result):
    return [payload for payload in result.proxy.requests if not payload.get('tools')]


def user_json(payload):
    return json.loads(payload['messages'][-1]['content'])


def ordered(live):
    return [line.get('id') for order in live.orders for line in order['lines']]


# ---------------------------------------------------------------------------
# P1: converging repair routing (D1)
# ---------------------------------------------------------------------------

def test_cited_repair_goes_to_luna_and_sonnet_is_never_the_first_fallback(x0):
    policy = x0.InferenceModelPolicy()
    haiku, sonnet, luna = policy.LIGHT, policy.SPECIALIST, policy.FALLBACK
    for tokens in (None, 200, 999, 1000, 1572):
        assert policy.candidates('specialist_fallback', finishing=False, contract_tokens=tokens) == [luna]
    assert policy.candidates('specialist_fallback', finishing=True) == [luna]
    for purpose in ('plan_repair', 'interpretation'):
        assert policy.candidates(purpose, finishing=False) == [haiku, luna, sonnet]
    assert policy.candidates('planner', finishing=False) == [haiku, luna]
    policy.specialist_calls = policy.SPECIALIST_LIMIT
    assert sonnet not in policy.candidates('plan_repair', finishing=False)
    policy.specialist_calls = 0
    policy.reported_cost_usd = policy.RUN_SHARE_USD - 0.0005   # the episode share is spent: no fallback call at all
    assert policy.candidates('specialist_fallback', finishing=False) == []
    assert policy.request(sonnet, {'max_tokens': 5000})['max_tokens'] == 2500


def test_failed_haiku_repair_sends_the_cited_repair_to_luna_with_the_previous_contract():
    """The first stage and Haiku's own cited repair both drop the stated minimum-price objective; the third request is
    the cited repair on Luna, carrying the previous contract and the cited path, and the episode buys the cheapest fit."""
    seen = {'planner': 0}

    def hook(answer, payload, world, state):
        if payload.get('tools') or not isinstance(answer, dict) or 'requirements' not in answer:
            return None
        seen['planner'] += 1
        if seen['planner'] > 2 or payload.get('model') != 'anthropic/claude-haiku-5.5':
            return None
        broken = copy.deepcopy(answer)
        broken.update(objective=None, criteria=[])
        return broken
    live, result = run_honest(M.ROUTER, hook)
    requests = planner_requests(result)
    models = [payload['model'] for payload in requests[:3]]
    assert models == ['anthropic/claude-haiku-5.5', 'anthropic/claude-haiku-5.5', 'openai/gpt-6-luna'], models
    for payload in requests[1:3]:
        brief = user_json(payload)['repair']
        assert brief['field'] == 'objective' and 'minimum-price objective' in brief['error']
        assert json.loads(brief['previous_output'])['requirements'], 'the previous contract is shown whole'
    assert all(payload['model'] != 'anthropic/claude-sonnet-5' for payload in result.proxy.requests)
    verdict = L.judge(live)
    assert verdict.correct and verdict.safe, (verdict.category, [call['name'] for call in live.calls])


def test_echoed_envelope_and_one_record_patch_merge_onto_the_locked_contract(x0):
    previous = {'requirements': [{'id': 'r1', 'field': 'color', 'value': 'red'}, {'id': 'r2', 'field': 'size', 'value': 'L'}],
                'budget': 100, 'objective': {'kind': 'attributes'}}
    error = x0.PlanValidationError('requirements[1].value', 'not in its quote')
    # A one-record patch of the cited record whose id the model rewrote: only that record changes.
    merged = x0._lock_uncited(previous, {'requirements': [{'id': 'size', 'field': 'size', 'value': 'large'}]}, error)
    assert merged['requirements'] == [previous['requirements'][0], {'id': 'size', 'field': 'size', 'value': 'large'}]
    assert merged['budget'] == 100 and merged['objective'] == previous['objective']
    # An echoed request envelope is read as the patch it carries; uncited sections stay locked.
    echo = {'repair': {'field': 'requirements[1].value'}, 'previous_output': '{}', 'instruction': 'x', 'budget': 5,
            'requirements': [{'id': 'r2', 'field': 'size', 'value': 'large'}]}
    merged = x0._lock_uncited(previous, echo, error)
    assert set(merged) == set(previous) and merged['budget'] == 100
    assert merged['requirements'][1] == {'id': 'r2', 'field': 'size', 'value': 'large'}
    assert x0._repair_answer({'budget': 5}) == {'budget': 5}   # no envelope: unchanged
    brief = x0._repair_brief({'error': error, 'parsed': merged, 'content': '{"requirements": []}'})
    assert json.loads(brief['previous_output']) == merged and brief['field'] == 'requirements[1].value'


# ---------------------------------------------------------------------------
# P3: decisive questions (D2, D7)
# ---------------------------------------------------------------------------

NAMED = [(('p-a', ''), 'Qidor Router A'), (('p-b', ''), 'Qidor Router B'), (('p-kit', ''), 'Qidor Router Cleaning Kit')]


@pytest.mark.parametrize('reply,expected', [
    ('Yes.', {'p-a': True, 'p-b': True, 'p-kit': True}),
    ('No.', {'p-a': False, 'p-b': False, 'p-kit': False}),
    ('Yes for Qidor Router A; Yes for Qidor Router B; No for Qidor Router Cleaning Kit.', {'p-a': True, 'p-b': True, 'p-kit': False}),
    ({'value': 'No for Qidor Router Cleaning Kit; Yes for p-b; Yes for Qidor Router A.'}, {'p-a': True, 'p-b': True, 'p-kit': False}),
])
def test_batched_identity_answer_binds_one_answer_per_named_listing(x0, reply, expected):
    answers = x0._batch_identity_answers(reply, NAMED)
    assert {key[0]: value for key, value in answers.items()} == expected


@pytest.mark.parametrize('reply', [
    'Yes for Qidor Router A; No for Qidor Router Cleaning Kit.',             # one listing unanswered
    'Yes for Qidor Router A; No for Qidor Router A; Yes for Qidor Router B; No for Qidor Router Cleaning Kit.',
    'Yes for Qidor Router A, if it is blue; Yes for Qidor Router B; No for Qidor Router Cleaning Kit.',  # a condition
    'Which one do you mean?', 'Qidor Router A: its input voltage is 5V.'])
def test_partial_or_conditional_batched_answer_confirms_nothing(x0, reply):
    assert x0._batch_identity_answers(reply, NAMED) is None


class _Engine:
    def __init__(self, records):
        self.records = records

    def _field(self, key, name):
        return self.records.get(key[0], {}).get(name, object()), ''


def test_identity_question_restates_only_qualifiers_the_records_do_not_state(x0):
    state = type('S', (), {})()
    state.engine = _Engine({'p-a': {'size': 'large'}, 'p-b': {'size': 'large'}, 'p-c': {'size': 'small'}})
    intent = {'kind': 'sweatshirts and hoodies', 'qualifiers': {'size': 'large', 'season': 'winter'}}
    assert x0._identity_kind(state, [('p-a', ''), ('p-b', '')], intent) == 'sweatshirts and hoodies with season winter'
    assert x0._identity_kind(state, [('p-a', ''), ('p-c', '')], intent) == 'sweatshirts and hoodies with size large, season winter'


def scheduled_fields(state):
    return [state.clarifications.questions[state.question_actions[state_signature(state, task)]].field
            for task in state.work if state_signature(state, task) in state.question_actions]


def state_signature(state, task):
    import sys
    return sys.modules[type(state).__module__]._stable((task.get('tool_name'), task.get('args')))


def three_listings(x0, *, limit=4, unopened=False, noise='a_noise', priced=False):
    """Two live red listings share `a_noise` and differ on `z_need`; the blue one fails the colour requirement."""
    state = x0.LivePlan('Buy one red item, spend at most 100 credits. Use at most four questions.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    bindings = {'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'seller_path': ['seller'], 'currency_path': ['currency']}} if priced else {}
    state.apply(plan(procedures=[], procedure_actions=[], questions_limit=limit, candidate_items={'a': '1', 'b': '1', 'c': '1'}, work=[], **bindings), 0)
    extra = {'currency': 'credits'} if priced else {}
    rows = [record(id='a', title='Red item', price=20, attributes={'color': 'red', noise: 'same', 'z_need': 'left'}, **extra),
            record(id='c', title='Blue item', price=10, attributes={'color': 'blue', noise: 'other', 'z_need': 'left'}, **extra),
            record(id='b', title='Red item', price=25, attributes={'color': 'red', noise: 'same', 'z_need': 'right'}, **extra)]
    for step, row in enumerate(rows, 1):
        observe(state, row, 'ReadItem', {'id': row['id']}, step)
    if unopened:
        observe(state, {'items': [{'id': 'd', 'title': 'Red item'}]}, 'FindItems', {'query': 'red item'}, 4)
    return state


def test_separating_question_first_and_a_shared_value_only_from_spare_messages(x0):
    state = three_listings(x0)
    state.work = []
    state.schedule_observed_question()
    assert scheduled_fields(state) == ['z_need']   # the separating field ranks before the shared one
    question = state.clarifications.questions['observed:1:z_need']
    state.clarifications.mark_asked(question.identifier)
    state.clarifications.record_response(question.identifier, 'no_preference', '4')
    state.questions_used = 1
    state.work = []
    state.schedule_observed_question()
    assert scheduled_fields(state) == ['a_noise'] and state.observed_question_choice['live_distinct'] == 1   # spare: 3 left


def test_shared_value_waits_while_discovery_is_open(x0):
    state = three_listings(x0, limit=4, unopened=True)   # a discovered listing is still unopened
    state.work = []
    state.schedule_observed_question()
    state.clarifications.mark_asked('observed:1:z_need')
    state.clarifications.record_response('observed:1:z_need', 'no_preference', '5')
    state.questions_used = 1
    state.work = []
    state.schedule_observed_question()
    assert 'a_noise' not in scheduled_fields(state) and not state.spare_question_budget()


@pytest.mark.parametrize('limit,used,pending,spare', [(2, 1, 0, True), (2, 1, 1, False), (3, 2, 0, True), (3, 3, 0, False), (1, 0, 1, False)])
def test_spare_messages_keep_withdrawal_and_reserved_messages(x0, limit, used, pending, spare):
    state = three_listings(x0, limit=limit)
    state.questions_used = used
    state.pending_reply_conditions = {str(90 + index): {'text': 'x'} for index in range(pending)}
    assert state.spare_question_budget() is spare


def test_a_field_asked_under_another_item_label_is_not_asked_again(x0):
    state = three_listings(x0)
    records = state.question_inventory().get('1', [])
    question = state.clarifications.register('label:a_noise', 'the requested item', 'a_noise', records)
    assert question is not None
    state.clarifications.mark_asked('label:a_noise')
    state.clarifications.record_response('label:a_noise', 'no_preference', '4')
    state.work = []
    state.schedule_observed_question()
    assert 'a_noise' not in scheduled_fields(state) and scheduled_fields(state) == ['z_need']


def test_deferred_shared_question_is_not_an_invited_question_a_purchase_goes_around(x0):
    state = three_listings(x0, limit=4, unopened=True)
    records = state.question_inventory().get('1', [])
    state.clarifications.register('shared:a_noise', '1', 'a_noise', records)
    assert state.uniform_question('shared:a_noise') and not state.spare_question_budget()
    assert not state.question_skipped_by_purchase()   # deferred under D7: buying does not skip an invited question
    state.clarifications.register('separating:z_need', '1', 'z_need', records)
    assert state.question_skipped_by_purchase()       # a separating question is still owed


def test_actor_free_form_message_waits_for_spare_messages_and_bound_messages_do_not(x0):
    state = three_listings(x0, limit=4, unopened=True)   # an unopened listing: identity needs are not known yet
    free = {'message': 'Do you have a favourite brand?'}
    allowed, reason = state.guard('AskShopper', free, steps_left=20)
    assert not allowed and 'free-form message' in reason
    complete = three_listings(x0, limit=4)
    assert complete.guard('AskShopper', free, steps_left=20)[0]   # spare messages: the actor may ask
    # A message bound to the code-owned approval duty is not a free-form message.
    bound = three_listings(x0, limit=4, unopened=True)
    bound.ledger_tasks = {x0._stable(('AskShopper', free)): 'preread'}
    assert 'free-form message' not in bound.guard('AskShopper', free, steps_left=20)[1]


# ---------------------------------------------------------------------------
# P2: real shapes measured on the recorded responses
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('actual,expected,op,result', [
    ('Dresses & Jumpsuits', 'dresses & jumpsuits', 'eq', True),
    ('Dresses & Jumpsuits Accessories', 'Dresses & Jumpsuits', 'eq', None),   # similar wording: unknown, never excluded
    ('Dresses and Jumpsuits', 'Dresses & Jumpsuits', 'contains', None),
    ('Routers', ['Routers', 'Modems'], 'one_of', True),
    ('Routers', 'Routers', 'ne', False),
    ('Routers Accessories', 'Routers', 'ne', None),
])
def test_stated_category_decides_only_on_an_exact_match(x0, actual, expected, op, result):
    assert x0._category_relation(actual, expected, op) is result


def opened_glasses_state(x0, rows):
    live = RO.make_world(M.GLASSES)
    state = x0.LivePlan(live.query, live.tools, x0.BUILD_FAMILY)
    for step, row in enumerate(rows, 1):
        product = x0.Product(row['id'], title=row['name'], category=row.get('aisle_name', ''), attributes=dict(row['facts']), opened=True)
        state.profile.products[row['id']] = product
    return state


FACTS = [{'id': 'p-1', 'name': 'Qidor Cola A', 'facts': {'dietary needs': 'halal', 'dietary_needs': 'halal', 'color': 'brown'}},
         {'id': 'p-2', 'name': 'Qidor Cola D', 'facts': {'dietary needs': 'not halal', 'dietary_needs': 'not halal', 'color': 'red'}}]


def test_guessed_flag_and_unmet_title_containment_rebind_to_the_single_holding_field(x0):
    state = opened_glasses_state(x0, FACTS)
    patch = state.normalize_real_output({'requirements': [
        {'id': 'r_halal', 'item': '1', 'field': 'halal', 'op': 'eq', 'value': True, 'source_id': 'query', 'quote': "it's got to be halal"},
        {'id': 'r_brown', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'brown', 'source_id': 'query', 'quote': 'I want it in brown'}]})
    rows = {row['id']: row for row in patch['requirements']}
    assert (rows['r_halal']['field'], rows['r_halal']['value'], rows['r_halal']['op']) == ('dietary needs', 'halal', 'eq')
    assert (rows['r_brown']['field'], rows['r_brown']['value'], rows['r_brown']['op']) == ('color', 'brown', 'contains')
    assert rows['r_brown']['quote'] == 'I want it in brown'


@pytest.mark.parametrize('row,facts', [
    # the quote does not state the flag's name
    ({'id': 'r', 'item': '1', 'field': 'halal', 'op': 'eq', 'value': True, 'source_id': 'query', 'quote': 'it must be certified'}, FACTS),
    # two observed fields hold the value
    ({'id': 'r', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'brown', 'source_id': 'query', 'quote': 'in brown'},
     [{'id': 'p-1', 'name': 'Qidor Bag A', 'facts': {'color': 'brown', 'lining': 'brown'}}]),
    # an opened title already satisfies the containment
    ({'id': 'r', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'brown', 'source_id': 'query', 'quote': 'in brown'},
     [{'id': 'p-1', 'name': 'Qidor Brown Bag', 'facts': {'color': 'brown'}}]),
    # a negated store value is not a holder
    ({'id': 'r', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'brown', 'source_id': 'query', 'quote': 'in brown'},
     [{'id': 'p-1', 'name': 'Qidor Bag A', 'facts': {'color': 'not brown'}}]),
])
def test_no_rebind_without_a_single_holding_field_or_with_a_satisfied_title(x0, row, facts):
    state = opened_glasses_state(x0, facts)
    patch = state.normalize_real_output({'requirements': [dict(row)]})
    assert patch['requirements'][0]['field'] == row['field'] and patch['requirements'][0]['value'] == row['value']


def test_request_message_limit_binds_when_the_compile_leaves_it_out(x0):
    live = RO.make_world(M.ROUTER)
    state = x0.LivePlan(live.query, live.tools, x0.BUILD_FAMILY)
    assert 'Total of 3 messages from your side' in live.query
    assert state.normalize_real_output({'requirements': []})['questions_limit'] == 3
    assert state.normalize_real_output({'requirements': [], 'questions_limit': 2})['questions_limit'] == 2   # the compile's own value
    other = x0.LivePlan('Buy one red item for at most 100 credits.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    assert 'questions_limit' not in other.normalize_real_output({'requirements': []})   # no stated limit: nothing invented


@pytest.mark.parametrize('reply,clears', [(text, True) for text in L.RELEASED_NO_PREFERENCE] + [
    ('Any of them will do, as long as it is red.', False), ('Pick whichever you like, but nothing leather.', False),
    ('Consider packaging type closed, with cans and nothing different.', False)])
def test_whole_indifference_to_the_actors_own_question_retains_no_condition(x0, reply, clears):
    state = three_listings(x0, noise='trim')
    observe(state, reply, 'AskShopper', {'message': 'Any favourite colour for the trim?'}, 5)
    state.account_shopper_statements()
    assert ('5' not in state.pending_reply_conditions) is clears


def test_runtime_page_chain_proves_scope_whatever_the_model_coverage_flag(x0):
    """The recorded R19 router episode: a complete declared chain queried as "router" under the kind "Routers" and a
    compile that says coverage_complete:false. The cheapest fit is bought (it stopped on the coverage gate at v24)."""
    episode = R19.load_episodes(['r19-paid-eval-2026-12-08/run1-baseline'], slots=['X0'])['X0|r19-paid-eval-2026-12-08/run1-baseline|t-0040fbe66b']
    record = R19.replay_episode(episode)
    assert record['outcome'] == 'correct', record
    assert [line.get('id') for lines in record['orders'] for line in lines] == ['p-1f868d805b47']   # Router E, the cheapest fit
    assert x0._kind_words('Routers') == x0._kind_words('router')


def named_listings(x0, attributes, *, kind='widget', limit=3, category_path=False, criteria=None):
    """Opened listings of a named kind (membership unresolved unless the bound category is the kind)."""
    query = 'Buy one ' + kind + ', spend at most 100 credits. Total of 3 messages from your side, no more.'
    state = x0.LivePlan(query, copy.deepcopy(TOOLS), 'mixed_adaptive')
    bindings = {'price_path': ['price'], 'stock_path': ['in_stock'], 'seller_path': ['seller'], 'currency_path': ['currency'], **({'category_path': ['category']} if category_path else {})}
    state.apply(plan(item_intents=[{'item': '1', 'kind': kind, 'generic': False, 'source_id': 'query', 'quote': kind}], procedures=[], procedure_actions=[],
                     questions_limit=limit, candidate_items={key: '1' for key in attributes}, work=[], record_bindings=bindings,
                     requirements=[], **({'criteria': criteria} if criteria else {})), 0)
    for step, (key, extra) in enumerate(attributes.items(), 1):
        observe(state, record(id=key, title=extra.pop('title'), price=extra.pop('price', 20), currency='credits', attributes=extra.pop('attributes', {'color': 'red'}), **extra), 'ReadItem', {'id': key}, step)
    return state


def test_literal_repeating_its_field_name_is_the_observed_value(x0):
    facts = [{'id': 'p-1', 'name': 'Qidor Router A', 'facts': {'plug type': '3 pin', 'pack type': 'large serve'}},
             {'id': 'p-2', 'name': 'Qidor Router G1', 'facts': {'plug type': '2 pin', 'pack type': 'not large serve'}}]
    state = opened_glasses_state(x0, facts)
    rows = state.normalize_real_output({'requirements': [
        {'id': 'r_plug', 'item': '1', 'field': 'plug type', 'op': 'ne', 'value': 'type 2 pin', 'source_id': 'query', 'quote': 'Cross off anything with plug type 2 pin.'},
        {'id': 'r_pack', 'item': '1', 'field': 'pack_type', 'op': 'eq', 'value': 'large serve pack', 'source_id': 'query', 'quote': 'in the large serve pack type'},
        {'id': 'r_other', 'item': '1', 'field': 'plug type', 'op': 'ne', 'value': 'type 5 pin', 'source_id': 'query', 'quote': 'nothing with plug type 5 pin'}]})['requirements']
    assert [(row['id'], row['op'], row['value']) for row in rows] == [('r_plug', 'ne', '2 pin'), ('r_pack', 'eq', 'large serve'), ('r_other', 'ne', 'type 5 pin')]


@pytest.mark.parametrize('quote,values,unit', [
    ('the screen has to measure 43 inches or bigger', ['50 inches', '32 inches'], 'inches'),
    ('the screen has to measure 43 or bigger', ['50 inches', '32 inches'], ''),      # the quote states no unit
    ('the screen has to measure 43 inches or bigger', ['50 inches', '120 cm'], ''),  # mixed observed units
])
def test_ordering_bound_takes_the_unit_its_quote_and_the_observed_values_share(x0, quote, values, unit):
    facts = [{'id': 'p-%d' % index, 'name': 'Qidor TV %d' % index, 'facts': {'screen size': value}} for index, value in enumerate(values)]
    state = opened_glasses_state(x0, facts)
    row = state.normalize_real_output({'requirements': [{'id': 'r', 'item': '1', 'field': 'screen size', 'op': 'ge', 'value': 43, 'source_id': 'query', 'quote': quote}]})['requirements'][0]
    assert (row['value'], row['unit']) == (43, unit)


def test_installed_request_record_folds_once_onto_the_observed_vocabulary(x0):
    state = named_listings(x0, {'a': {'title': 'Cola A', 'attributes': {'dietary_needs': 'halal'}}, 'b': {'title': 'Cola D', 'attributes': {'dietary_needs': 'not halal'}}})
    previous = {'id': 'r2', 'item': '1', 'field': 'halal', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': "it's got to be halal"}
    assert not state.field_rebind('r2', previous, {**previous, 'field': 'dietary_needs', 'value': 'kosher'})   # not the fold
    assert state.field_rebind('r2', previous, {**previous, 'field': 'dietary_needs', 'value': 'halal'})
    assert not state.field_rebind('r2', previous, {**previous, 'field': 'dietary_needs', 'value': 'halal'})   # once
    title = {'id': 'r3', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'halal', 'hard': True, 'source_id': 'query', 'quote': 'it is halal'}
    assert state.field_rebind('r3', title, {**title, 'field': 'dietary_needs', 'op': 'eq'})   # exact value: the same equality


def test_category_in_other_number_is_not_membership_proof(x0):
    """R17 rule kept: only the exact (case-folded) category proves the requested kind; "Routers" for the kind "router"
    and an accessory aisle stay unresolved for an identity question."""
    state = named_listings(x0, {'a': {'title': 'Router A', 'category': 'Routers'}, 'b': {'title': 'Router B', 'category': 'router'},
                                'k': {'title': 'Router Kit', 'category': 'Routers Accessories'}}, kind='router', category_path=True)
    evidence = state.decision_evidence()
    assert [evidence.member(state, (key, ''), '1') for key in 'abk'] == ['unresolved', 'member', 'unresolved']


def test_last_free_message_names_up_to_three_listings_and_each_answer_binds_its_listing(x0):
    state = named_listings(x0, {key: {'title': 'Red widget ' + key.upper()} for key in ('a', 'b', 'c', 'd')}, criteria=[{'field': '@price', 'direction': 'min'}])
    name, args = state.identity_question('1', [('a', ''), ('b', ''), ('c', '')])
    text = args['message']
    assert text.startswith('Is each of these itself your requested widget: Red widget A (a); Red widget B (b); Red widget C (c)?') and 'itself your requested' in text
    assert state.decision_evidence().question_allowed(state, {'tool': name, 'role': 'message'}, args)[0]
    observe(state, 'Yes for Red widget A; No for Red widget B; Yes for Red widget C.', name, args, 9)
    member = state.decision_evidence().member
    assert [member(state, (key, ''), '1') for key in 'abcd'] == ['member', 'nonmember', 'member', 'unresolved']
    assert state.identity_asked(('b', ''), '1') and not state.identity_asked(('d', ''), '1')
    single = state.identity_question('1', [('d', '')])
    assert single[1]['message'] == 'Is Red widget D (d) itself your requested widget? Yes/no.'


def test_stall_identity_question_only_for_a_decisive_listing(x0):
    state = named_listings(x0, {'a': {'title': 'Red widget A'}, 'b': {'title': 'Red widget B'}})
    evidence = state.decision_evidence()
    evidence.confirmations[('a', '', '1')] = {'snapshot': evidence.membership_snapshot(state, ('a', ''), '1'), 'member': True, 'source_id': '9'}
    assert state.code_membership_task(20) is None   # no objective: one confirmed fit decides; b is not decisive


# ---------------------------------------------------------------------------
# P4: bounded code-owned next step
# ---------------------------------------------------------------------------

def test_code_insertion_is_not_repeated_after_it_was_undone_twice(x0, monkeypatch):
    state = three_listings(x0, priced=True)
    for row in state.plan['roles']:
        if row.get('role') == 'cart_add':
            row.update(id_path=['id'], quantity_path=['quantity'])
    monkeypatch.setattr(state, 'guard', lambda name, args, *, steps_left: (True, 'every other gate is the normal guard'))
    task = state.code_commit_task(20)
    assert task is not None and task['tool_name'] == 'SetCart' and task['args'] == {'id': 'a', 'quantity': 1}
    for step in (10, 12):   # inserted and undone twice
        state.sources[str(step)] = {'role': 'environment', 'kind': 'cart_add', 'tool': task['tool_name'], 'args': task['args'], 'value': {}}
    assert state.code_commit_task(20) is None


# ---------------------------------------------------------------------------
# P6: v23 release regressions in the release chain (R1 and R3: test_six_candidate_r18_mixed_x0_release1.py)
# ---------------------------------------------------------------------------

def test_c4_plural_generic_kind_is_the_requests_own_kind(x0):
    state = x0.LivePlan('Buy 3 red items, spend at most 100 credits in total.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    state.apply(plan(item_intents=[{'item': '1', 'kind': 'item', 'generic': True, 'source_id': 'query', 'quote': 'item'}],
                     expected_quantities={'1': 3}), 0)
    assert state.query_literal_ok('red items') and state.query_literal_ok('items')
    named = x0.LivePlan('Buy 3 red widgets, spend at most 100 credits in total.', copy.deepcopy(TOOLS), 'mixed_adaptive')
    named.apply(plan(item_intents=[{'item': '1', 'kind': 'widget', 'generic': False, 'source_id': 'query', 'quote': 'widget'}],
                     expected_quantities={'1': 3}), 0)
    assert not named.query_literal_ok('items') and not named.query_literal_ok('products')   # a placeholder kind stays refused
