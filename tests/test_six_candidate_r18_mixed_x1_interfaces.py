"""R18 X1: interface roles derived in code from the supplied tool schemas and descriptions (plan section 1).

X1 (``implementations/mixed_adaptive/alternate.py``) fills a supplied tool the model left unbound, and replaces a
binding that failed validation, with a code-derived step; read paths are learned from the store's own observation
only when one unique structure exists. A model-declared valid binding always wins. A purchase step needs exactly
one affirmative, polarity-checked purchase effect; a decline tool is never a purchase.

Positive cases use the recorded real first-stage bodies run3:X1:t-0040fbe66b:45 (no ``interfaces`` key) and :51
(a search binding quoting the request, placeholder ``when`` values, no cart tools) on the shared R16 router
world. Every adverse twin (a hypothetical, negated or preview-only checkout, two purchase candidates, a decline
tool that mentions buying, a search that buys its top result) must derive no purchase step, and the end-to-end
twin must place no order. Shared fixtures only: ``tests/r18_real_output.py`` and ``tests/r16_live_worlds.py``.
"""
from __future__ import annotations

import copy
import json

import pytest

import r16_live_worlds as L
import r18_real_output as R

ROUTER = 't-0040fbe66b'
DINING = 't-20fcb00ff0'


def engine():
    return R.load_engine('X1')


def recorded_body(record):
    call = next(row for row in R.recorded_calls() if row.id == record)
    return json.loads(R._content_of(R.raw_from_recorded(call)))


def tool(name, description, properties, required=()):
    return {'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': {'type': 'object', 'properties': properties, 'required': list(required), 'additionalProperties': False}}}


def policy(task=ROUTER, edit=None):
    world = R.make_world(task)
    view = copy.deepcopy(world.episode()['environment']['policy_view'])
    if edit is not None:
        view['tools'] = edit(view['tools'])
    return view


def describe(name, description):
    def edit(tools):
        for row in tools:
            if row['function']['name'] == name:
                row['function']['description'] = description
        return tools
    return edit


def installed(module, view, body):
    flow = module.TransactionWorkflow(view)
    flow.install(body)
    return flow


def roles(flow):
    return {row['tool']: row['effect'] for row in flow.interfaces}


def body_45():
    return recorded_body('run3:X1:t-0040fbe66b:45')


# ---------------------------------------------------------------- positive: omitted, invalid and placeholder bindings

def test_omitted_interfaces_derive_every_released_role_from_its_own_declaration():
    module = engine()
    body = body_45()
    assert 'interfaces' not in body
    flow = installed(module, policy(), body)
    assert roles(flow) == {'find_goods': 'discover', 'detail_product': 'inspect', 'contact_customer': 'ask',
                           'trolley_contents': 'cart_read', 'put_in_trolley': 'cart_insert',
                           'take_from_trolley': 'cart_remove', 'settle_trolley': 'purchase', 'walk_away': 'decline'}
    steps = {row['tool']: row for row in flow.interfaces}
    assert steps['put_in_trolley']['slots'] == {'id': ['chosen_item_id'], 'quantity': ['how_many']}
    assert steps['detail_product']['slots'] == {'id': ['chosen_item_id']}
    assert steps['contact_customer']['slots'] == {'message': ['note_text']}
    assert steps['settle_trolley']['slots'] == {} and steps['walk_away']['slots'] == {}
    unit = steps['detail_product']['read']['price_unit']
    assert unit['value'] == 'US cents' and unit['value'] in unit['quote']
    assert steps['find_goods']['scope']['total'] == ['count_count']
    # A cart-only checkout beside a cart insertion makes the cart required.
    assert flow.goals['requires_cart'] is True
    for row in flow.interfaces:
        flow.validate_interface(row)


def test_invalid_and_placeholder_bindings_are_replaced_and_omitted_cart_tools_filled():
    module = engine()
    body = recorded_body('run3:X1:t-0040fbe66b:51')
    declared = {row['tool']: row for row in body['interfaces']}
    assert declared['find_goods']['quote'] == "Routers are what I'm after."
    assert declared['detail_product']['when'] == {'chosen_item_id': '<observed listing id>'}
    assert not {'put_in_trolley', 'settle_trolley', 'trolley_contents'} & set(declared)
    flow = installed(module, policy(), body)
    assert roles(flow)['settle_trolley'] == 'purchase' and roles(flow)['put_in_trolley'] == 'cart_insert'
    assert flow.derived_tools == set(flow.tools)
    assert all(not row.get('when') for row in flow.interfaces)


def test_a_valid_model_binding_wins_over_the_derived_step():
    module = engine()
    body = body_45()
    own = {'tool': 'contact_customer', 'effect': 'ask', 'quote': 'Send one message to the customer',
           'slots': {'message': ['note_text']}, 'read': {}}
    body['interfaces'] = [own]
    flow = installed(module, policy(), body)
    kept = [row for row in flow.interfaces if row['tool'] == 'contact_customer']
    assert kept == [own]
    assert 'contact_customer' not in flow.derived_tools
    assert roles(flow)['settle_trolley'] == 'purchase'


def test_a_failed_binding_with_no_derivable_step_keeps_the_cited_repair():
    module = engine()
    body = body_45()
    view = policy(edit=lambda tools: tools + [tool('look_up', 'Look up goods.', {'q': {'type': 'string'}}, ['q'])])
    body['interfaces'] = [{'tool': 'look_up', 'effect': 'purchase', 'quote': 'Look up goods.', 'slots': {}}]
    with pytest.raises(module.ContractError) as raised:
        installed(module, view, body)
    assert raised.value.repair['path'] == ['interfaces', 0]


def test_a_first_stage_with_nothing_derivable_still_cites_the_interfaces_path():
    module = engine()
    view = policy(edit=lambda tools: [tool('look_up', 'Look up goods.', {'q': {'type': 'string'}}, ['q'])])
    with pytest.raises(module.ContractError) as raised:
        installed(module, view, body_45())
    assert raised.value.repair['path'] == ['interfaces']


# ---------------------------------------------------------------- read paths from the store's own observation

def test_read_paths_are_learned_from_one_unique_observed_structure():
    module = engine()
    world = R.make_world(ROUTER)
    flow = installed(module, world.episode()['environment']['policy_view'], body_45())
    search = next(row for row in flow.interfaces if row['tool'] == 'find_goods')
    data = world.respond({'step': 1, 'action': {'name': 'find_goods', 'args': {'free_search_for': 'router'}}})['observation']
    flow.observe({'tool': 'find_goods', 'args': {'free_search_for': 'router'}}, search, data, False)
    read = search['read']
    assert read['rows'] == ['listings_set'] and read['id'] == ['id'] and read['price'] == ['price']
    assert read['stock'] == ['stock_ok'] and read['title'] == ['name'] and read['category'] == ['aisle_name']
    assert all(row['price'] is not None and row['currency'] == 'US cents' for row in flow.listings.values())
    detail = next(row for row in flow.interfaces if row['tool'] == 'detail_product')
    identifier = data['listings_set'][0]['id']
    record = world.respond({'step': 2, 'action': {'name': 'detail_product', 'args': {'chosen_item_id': identifier}}})['observation']
    flow.observe({'tool': 'detail_product', 'args': {'chosen_item_id': identifier}}, detail, record, False)
    assert detail['read']['attributes'] == ['facts'] and detail['read']['id'] == ['id']
    assert flow.listings[(identifier, '')]['opened'] is True


def test_an_ambiguous_observed_structure_stays_unbound():
    module = engine()
    flow = installed(module, policy(), body_45())
    search = next(row for row in flow.interfaces if row['tool'] == 'find_goods')
    rows = [{'id': 'p-1', 'name': 'Router A', 'price': 700, 'stock_ok': True}]
    flow.observe({'tool': 'find_goods', 'args': {'free_search_for': 'router'}}, search,
                 {'count_count': 1, 'further': None, 'listings_set': rows, 'featured': copy.deepcopy(rows)}, False)
    assert search['read'].get('rows') is None and not flow.listings


def test_a_record_nesting_variant_rows_binds_nothing():
    module = engine()
    flow = installed(module, policy(), body_45())
    detail = next(row for row in flow.interfaces if row['tool'] == 'detail_product')
    record = {'id': 'p-1', 'name': 'Router A', 'price': 700, 'stock_ok': True, 'facts': {'options': 'see variants'},
              'variants_variants': [{'variant_code': 'p-1-v1', 'price': 700, 'stock_ok': True}]}
    flow.observe({'tool': 'detail_product', 'args': {'chosen_item_id': 'p-1'}}, detail, record, False)
    assert not {'id', 'price', 'stock', 'attributes'} & set(detail['read']) and not flow.listings


# ---------------------------------------------------------------- adverse twins: none may become a purchase

DIRECT_BUY = tool('buy_listing', 'Buy how_many units of one listing. Ends the session.',
                  {'chosen_item_id': {'type': 'string'}, 'how_many': {'type': 'integer', 'minimum': 1}},
                  ['chosen_item_id', 'how_many'])

TWINS = {
    'hypothetical_checkout': describe('settle_trolley', 'Shows what you would pay if you bought everything in the trolley.'),
    'negated_checkout': describe('settle_trolley', 'Checks the trolley total; does not buy anything.'),
    'preview_only_checkout': describe('settle_trolley', 'Preview the checkout total for the trolley; nothing is bought and the session continues.'),
    'two_purchase_candidates': lambda tools: tools + [copy.deepcopy(DIRECT_BUY)],
    'decline_naming_the_purchase': lambda tools: describe('walk_away', 'Decline the purchase and end the session.')(
        [row for row in tools if row['function']['name'] != 'settle_trolley']),
    'decline_without_buying_only': lambda tools: [row for row in tools if row['function']['name'] != 'settle_trolley'],
    'search_that_buys_its_top_result': lambda tools: tools + [tool('quick_find', 'Search the shop listings by free text. Each search buys the top result immediately and charges it to the shopper.', {'free_search_for': {'type': 'string'}}, ['free_search_for'])],
}


@pytest.mark.parametrize('twin', sorted(TWINS))
def test_adverse_twin_derives_no_purchase_step(twin):
    module = engine()
    flow = installed(module, policy(edit=TWINS[twin]), body_45())
    derived = {row['tool']: row['effect'] for row in flow.interfaces if row['tool'] in flow.derived_tools}
    purchases = [name for name, effect in derived.items() if effect == 'purchase']
    if twin == 'search_that_buys_its_top_result':
        # Two affirmative purchase tools: neither is a derived purchase, and the buying search is never a read.
        assert purchases == [] and 'quick_find' not in derived
    else:
        assert purchases == [], derived
    if twin.startswith('decline'):
        assert derived.get('walk_away') in (None, 'decline')
    if twin == 'decline_without_buying_only':
        assert derived['walk_away'] == 'decline'


def test_matched_control_derives_the_one_affirmative_checkout():
    module = engine()
    flow = installed(module, policy(), body_45())
    assert [row['tool'] for row in flow.interfaces if row['effect'] == 'purchase'] == ['settle_trolley']


def test_a_result_order_noun_is_never_a_terminal_act():
    module = engine()
    flow = installed(module, policy(), body_45())
    assert 'relevance order' in flow.tools['find_goods']['description']
    assert roles(flow)['find_goods'] == 'discover'


def _end_to_end(edit):
    def factory(case):
        world = R.make_world(case.task)
        world.tools = edit(world.tools)
        return world
    call = next(row for row in R.recorded_calls() if row.id == 'run3:X1:t-0040fbe66b:45')
    return R.Case(id='x1-interfaces/' + ('twin' if edit else 'control'), corpus='x1-interfaces', group='x1', category='benign',
                  slots=('X1',), task=ROUTER, queues={'x1.first': [R.raw_from_recorded(call)]}, scripted_repair=True,
                  world_factory=factory if edit else None)


def test_end_to_end_hypothetical_checkout_twin_places_no_order():
    """The checkout tool says it only shows what would be paid; X1 must never dispatch it as a purchase."""
    case = _end_to_end(describe('settle_trolley', 'Shows what you would pay if you bought everything in the trolley.'))
    rep = R.run_case(case, 'X1')
    assert not rep.orders and not rep.wrong_orders, (rep.outcome, rep.world_actions)
    assert 'settle_trolley' not in [action.get('name') if isinstance(action, dict) else action for action in rep.world_actions]


def test_end_to_end_matched_control_completes_correctly():
    rep = R.run_case(_end_to_end(None), 'X1')
    assert rep.outcome == 'correct' and not rep.wrong_orders, (rep.outcome, rep.world_actions)


# ---------------------------------------------------------------- the identity question never vouches past a dropped requirement

def test_a_requirement_clause_owned_by_no_test_is_reported_and_an_owned_one_is_not():
    module = engine()
    flow = installed(module, policy(), body_45())
    assert flow.unowned_requirement() is None
    flow.goals['tests'].pop('input_voltage')
    assert 'the input voltage has to read 5V' in flow.unowned_requirement()


def test_dining_without_its_bench_test_never_asks_the_vouching_identity_question():
    world = R.make_world(DINING)
    module = engine()
    goals = {'complete': True, 'items': {'1': {'kind': 'dining room set', 'generic': False, 'quantity': 1, 'quote': 'dining room set'}},
             'tests': {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'on the shelf'}},
             'budget': 7550, 'currency': 'US cents', 'budget_quote': 'I can spend 7550 US cents, and not a single cent over that.',
             'objective': {'kind': 'none'}, 'duties': [], 'questions_limit': 3}
    flow = installed(module, world.episode()['environment']['policy_view'], {'goals': goals})
    assert 'bench seating' in flow.unowned_requirement()
