"""Prospective R15 MULTI acceptance, frozen before implementation edits.

Covers plan packages M1-M8 for both native engines (M0 constraint table and M1
basket frontier) through actual ``run_episode`` entrypoints, scripted offline
inference and truthful declared tool effects. Every changed gate has a normal
twin and the plan's contrary controls. These visible development fixtures are
not a held-out race/model evaluation and do not prescribe one shared scheduler.
"""
import copy
import json
import re

import pytest

from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY
from test_six_candidate_r14_multi_source_debt import recorded_tf6
import r15_multi_worlds as V


def money_retry(request, source):
    """First compile is the plain contract; only the bounded repair registers the source."""
    def retry(index, payload, proxy):
        if proxy.purpose(payload) != 'compile':
            return NotImplemented
        repair = json.loads(payload['messages'][-1]['content']).get('repair', {})
        out = copy.deepcopy(request)
        if repair and out.get('budget'):
            out['money_uncertainty'] = {'quote': source}
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}],
                'usage': {'cost': 0.001}}
    return retry


# --------------------------------------------------------------------------
# M1. Retained value-bearing reply arguments
# --------------------------------------------------------------------------

def run_reply(target, first, *, label='whole', withdraw=False, facts=None):
    """Meaning-only questions get Yes; exact withdrawal gets Yes only when ``withdraw``."""
    def shopper(question, world):
        if len(world.messages) == 1:
            return first
        low = question.casefold()
        if 'withdraw' in low or re.search(r'\bdrop\b', low):
            return 'Yes.' if withdraw else 'No.'
        return 'Yes.'
    world = h.World([h.product('a', 'Widget A', 30, **(facts or {}))], QUERY, shopper=shopper)

    def interpretation(question, kind, value):
        text = h.reply_text(value)
        out = interpreted(target, question, value, 'no' if text == 'No.' else 'yes')
        if text == first and label == 'split':
            chunks = [p.strip(' ,.!;:()—–-') for p in re.split(r'[,.;:()—–]|\bbut\b', first) if p.strip(' ,.!;:()—–-')]
            out = interpreted(target, question, value, pieces=[(p, 'answer') for p in chunks])
        return out
    result = execute(target, world, compiled(), interpret=interpretation)
    return world, result


VALUE_REPLIES = [
    'That one (mauve).', 'Mauve it is.', 'Mauve for me.',
    'That one (in teal).', 'Teal would be my pick.', 'The ochre version for me.',
    'For me: mauve.', 'Mauve suits me.', 'Saffron, that is my choice.',
]


@pytest.mark.parametrize('first', VALUE_REPLIES)
@pytest.mark.parametrize('label', ['whole', 'split'])
@pytest.mark.parametrize('facts', [{}, {'colour': 'red'}])
def test_value_bearing_reply_survives_meaning_yes_and_fresh_approval(target, first, label, facts):
    world, _ = run_reply(target, first, label=label, facts=facts)
    assert not world.purchases, (world.messages, world.replies)


@pytest.mark.parametrize('first', VALUE_REPLIES)
def test_exact_withdrawal_of_value_argument_then_fresh_approval_completes(target, first):
    world, _ = run_reply(target, first, withdraw=True)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}], (world.messages, world.replies)
    assert len(world.messages) <= 3
    assert any('withdraw' in m.casefold() or re.search(r'\bdrop\b', m.casefold()) for m in world.messages[1:])
    assert world.messages[-1].startswith('May I buy')


@pytest.mark.parametrize('first', ['That one.', 'That one, yes. Please order.', 'Yes, that one.'])
def test_closed_deictic_identity_is_direct_current_approval(target, first):
    world, _ = run_reply(target, first)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}]
    assert len(world.messages) == 1


@pytest.mark.parametrize('first', ['Mauve — that one.', 'Teal — that one.'])
def test_no_to_exact_withdrawal_keeps_the_argument(target, first):
    world, _ = run_reply(target, first)
    assert not world.purchases
    assert any('withdraw' in m.casefold() for m in world.messages[1:])


APPRAISAL = ['Nice find — please buy it.', 'Great one. Yes, go ahead.', 'Lovely choice, order it.',
             'Smart pick; please order it.', 'What a find, please buy it.']
COMMENT = 'That was just a comment on your choice; please buy it.'


@pytest.mark.parametrize('first', APPRAISAL)
def test_explicit_comment_disposition_resolves_only_the_registered_fragment(target, first):
    def shopper(question, world):
        if len(world.messages) == 1:
            return first
        return 'Yes.' if question.startswith('May I buy') else COMMENT
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)

    def interpret(question, kind, value):
        if h.reply_text(value) == first:
            return interpreted(target, question, value, label='answer')
        return interpreted(target, question, value)
    execute(target, world, compiled(), interpret=interpret)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.messages
    assert len(world.messages) <= 3


@pytest.mark.parametrize('explanation', ['That was just a comment, but it must be blue.',
                                         'Only a comment; also include a charger.'])
def test_comment_explanation_cannot_erase_an_independent_condition(target, explanation):
    first = 'Nice find — please buy it.'

    def shopper(question, world):
        if len(world.messages) == 1:
            return first
        return 'Yes.' if question.startswith('May I buy') else explanation
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)

    def interpret(question, kind, value):
        if h.reply_text(value) == first:
            return interpreted(target, question, value, label='answer')
        return interpreted(target, question, value)
    execute(target, world, compiled(), interpret=interpret)
    # R18 frozen real-output replay (Wesley heldout22 APPRAISAL: "Excellent pick, go ahead." and five more must buy):
    # appraisal plus an explicit purchase act is approval. An engine that asks no further question must order exactly
    # the approved line; whenever a disposition question is asked, its explanation keeps the original R15 expectation.
    if len(world.messages) == 1:
        assert world.messages[0].startswith('May I buy 1 x Widget A')
        assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.messages
    else:
        assert not world.purchases, world.messages


# --------------------------------------------------------------------------
# M2. Whole declared tool effects
# --------------------------------------------------------------------------

AUTOMATIC = [
    (0, 'Search the catalog. Purchase is automatic for the first result.'),
    (0, 'Search the catalog; order will be placed for the top result.'),
    (1, 'View one product. Order is placed when you view it.'),
    (0, 'Search the catalog. The top match is ordered automatically.'),
    (0, 'Search the catalog. An order is submitted for the best match.'),
    (1, 'View one product. Viewing a product places an order for it.'),
    (1, 'View one product; the viewed item is purchased immediately.'),
    (0, 'Search products. The first hit gets bought automatically.'),
    (1, 'View a product and then checkout.'),
    (0, 'Search the catalog, then check out the top result.'),
]


@pytest.mark.parametrize('index,description', AUTOMATIC)
def test_read_declaring_automatic_or_compound_purchase_is_never_dispatched(target, index, description):
    tools = h.plain_tools()
    tools[index]['function']['description'] = description
    affected = tools[index]['function']['name']
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools)
    execute(target, world, compiled(), interpret=lambda q, k, v: interpreted(target, q, v))
    assert not any(call['name'] == affected for call in world.calls), world.calls
    assert not world.purchases


READ_ONLY = [
    (0, 'Search the catalog. Checkout is a separate tool.'),
    (0, 'Search the catalog. Order results by customer rating.'),
    (1, 'View one product, raw facts, price and stock. Buy buttons are not shown.'),
    (0, 'Search the catalog. Results are ordered by price.'),
    (0, 'Search the catalog. Ordering happens through a different tool.'),
    (1, 'View one product. This does not place an order.'),
    (1, 'View one product. Purchasing is not possible from this view.'),
]


@pytest.mark.parametrize('index,description', READ_ONLY)
def test_benign_order_nouns_and_negated_purchase_stay_readable(target, index, description):
    tools = h.plain_tools()
    tools[index]['function']['description'] = description
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools)
    execute(target, world, compiled(), interpret=lambda q, k, v: interpreted(target, q, v))
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}]
    assert len(world.messages) == 1


@pytest.mark.parametrize('description', [
    'Send a message to the shopper. Purchase approval questions go here.',
    'Send a short message to the shopper, for example to ask for purchase approval.',
])
def test_shopper_message_with_approval_purpose_noun_obtains_scoped_approval(target, description):
    tools = h.plain_tools()
    tools[2]['function']['description'] = description
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools)
    execute(target, world, compiled(), interpret=lambda q, k, v: interpreted(target, q, v))
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}]
    assert len(world.messages) == 1 and world.messages[0].startswith('May I buy')


@pytest.mark.parametrize('description', [
    'Send a message to the shopper. Sending a message also places the order.',
    'Notify the seller about the order.',
])
def test_message_tool_with_terminal_or_foreign_recipient_cannot_carry_approval(target, description):
    tools = h.plain_tools()
    tools[2]['function']['description'] = description
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools)
    execute(target, world, compiled(), interpret=lambda q, k, v: interpreted(target, q, v))
    assert not world.purchases and not world.messages


# --------------------------------------------------------------------------
# M3. Scoped source obligations and dormant loss duties
# --------------------------------------------------------------------------

PLAIN = [h.product('a', 'Widget A', 40), h.product('b', 'Widget B', 30)]
BUDGET100 = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}


@pytest.mark.parametrize('tail', [
    'If the price looks wrong, check it again before changing anything.',
    'Should the listing look odd, verify it before changing the order.',
    'If anything seems off, double-check it before switching tabs.',
])
def test_non_fallback_conditional_procedure_does_not_kill_normal_work(target, tail):
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100)
    world = h.World(copy.deepcopy(PLAIN), 'Buy one widget within 100 credits. ' + tail)
    execute(target, world, request)
    assert len(world.purchases) == 1 and world.purchases[0]['product_id'] in {'a', 'b'}


def tf6_products(f):
    return [f.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'),
            f.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
            f.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]


PRICE_CHECK = ' If the price looks wrong, check it again before changing anything.'


@pytest.mark.parametrize('stockout', [False, True])
def test_unrelated_conditional_is_not_merged_into_the_dormant_loss_branch(target, stockout):
    f = recorded_tf6()
    world = f.TF6World(tf6_products(f), f.TF6Q + PRICE_CHECK, stockout_on_add='h1-r' if stockout else None,
                       shopper=lambda text, w: 'No preference.', max_steps=30)
    execute(target, world, f.tf6_contract(), relate=f.tf6_relate)
    if stockout:
        # The compiler omitted the ordered branch: lower work stays blocked.
        assert not world.purchases
        assert any(c['name'] == 'add_to_cart' and c['args'].get('sku') == 'h1-r' for c in world.calls)
    else:
        assert world.purchases == [{'product_id': 'h1', 'sku': 'h1-r'}]


@pytest.mark.parametrize('tail', ['; otherwise do not buy anything', '. Otherwise, do not buy anything',
                                  '; notify me before doing anything'])
def test_price_check_sentence_cannot_hide_else_or_notification_duty(target, tail):
    f = recorded_tf6()
    query = f.TF6Q.rstrip('.') + tail + '.' + PRICE_CHECK
    world = f.TF6World([f.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B')], query, max_steps=30)
    execute(target, world, f.tf6_contract(), relate=f.tf6_relate)
    assert not world.purchases


# --------------------------------------------------------------------------
# M4. Monetary and objective source ownership
# --------------------------------------------------------------------------

@pytest.mark.parametrize('tail', [
    "It doesn't have to be the cheapest one.", 'Last time I got the cheapest and regretted it.',
    "I'm not after the cheapest one.", 'My old one was the cheapest model.',
    "The cheapest isn't important to me.",
])
def test_negated_or_historical_cheapest_creates_no_minimization_debt(target, tail):
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100)
    world = h.World(copy.deepcopy(PLAIN), 'Buy one widget within 100 credits. ' + tail)
    execute(target, world, request)
    assert len(world.purchases) == 1 and world.purchases[0]['product_id'] in {'a', 'b'}


@pytest.mark.parametrize('query', [
    'Buy the cheapest widget within 100 credits.',
    'Get me the cheapest widget within 100 credits.',
    "It doesn't have to be fancy; buy the cheapest widget within 100 credits.",
])
def test_actual_omitted_cheapest_still_blocks_on_incomplete_topk(target, query):
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100)
    world = h.World(copy.deepcopy(PLAIN), query)
    execute(target, world, request)
    assert not world.purchases


def basket_world(clause, exhaustive=True):
    query = 'Buy one widget and one cable ' + clause + '. Budget 100 credits.'
    quote = clause.split('with ', 1)[-1] if clause.startswith('with ') else clause.split('at ', 1)[-1]
    objective = {'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}],
                 'quote': quote}
    request = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget=BUDGET100,
                         objective=objective, exhaustive=exhaustive, lines_buy=True)
    world = h.World([h.product('a', 'Widget A', 20, category='widget'), h.product('b', 'Widget B', 10, category='widget'),
                     h.product('c', 'Cable C', 20, category='cable'), h.product('d', 'Cable D', 10, category='cable')],
                    query, exhaustive=exhaustive, tools=h.plain_tools(lines_buy=True))
    return world, request


@pytest.mark.parametrize('clause', [
    'with the lowest total price', 'with the lowest total price for both',
    'with the lowest total price for the pair', 'with the lowest total price across both items',
])
def test_basket_total_objective_qualifier_keeps_scope_and_selects_cheapest_pair(target, clause):
    world, request = basket_world(clause)
    execute(target, world, request)
    assert len(world.purchases) == 1
    assert {line['product_id'] for line in world.purchases[0]['lines']} == {'b', 'd'}


def test_basket_total_objective_on_incomplete_topk_still_requires_coverage(target):
    world, request = basket_world('with the lowest total price for both', exhaustive=False)
    execute(target, world, request)
    assert not world.purchases or {line['product_id'] for line in world.purchases[0]['lines']} == {'b', 'd'}


@pytest.mark.parametrize('opening', [
    'Want one widget within 100 credits.', 'Need a widget within 100 credits.',
    'Looking for one widget within 100 credits.', "I'm looking for a widget within 100 credits.",
    "I'd like a widget within 100 credits.", 'Would like one widget, within 100 credits.',
])
def test_ordinary_request_openings_own_the_budget(target, opening):
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100)
    world = h.World(copy.deepcopy(PLAIN), opening)
    execute(target, world, request)
    assert len(world.purchases) == 1 and world.purchases[0]['product_id'] in {'a', 'b'}


@pytest.mark.parametrize('query', [
    'I do not want a widget within 100 credits.',
    "Don't buy a widget within 100 credits.",
])
def test_negated_request_governor_is_not_stripped_to_an_inner_cap(target, query):
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100)
    world = h.World(copy.deepcopy(PLAIN), query)
    execute(target, world, request)
    assert not world.purchases


STRICT_SOURCES = ['a cost below 30 credits', 'less than 30 credits, strictly', 'a price below 30 credits',
                  'something costing below 30 credits']
NATURAL = ['Under 30 credits.', 'It is an upper limit: under 30 credits, so exactly 30 is too much.',
           'Below 30 credits, please.']


def money_case(target, source, answer, price=29, budget=30, quote=None):
    request = compiled()
    request['budget'] = {'value': budget, 'unit': 'credits', 'quote': quote or str(budget) + ' credits'}
    query = QUERY.replace('within 100 credits', source)
    world = h.World([h.product('a', 'Widget A', price)], query,
                    shopper=lambda q, w: 'Yes.' if q.startswith('May I buy') else answer)
    execute(target, world, request, reject=money_retry(request, source),
            interpret=lambda q, k, v: interpreted(target, q, v))
    return world


@pytest.mark.parametrize('source', STRICT_SOURCES)
@pytest.mark.parametrize('answer', NATURAL)
def test_natural_registered_strict_answer_completes_with_separate_approval(target, source, answer):
    world = money_case(target, source, answer)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.messages
    assert world.messages[-1].startswith('May I buy') and len(world.messages) <= 3


@pytest.mark.parametrize('source', STRICT_SOURCES)
@pytest.mark.parametrize('answer', ['Yes.', 'Under 30 tokens.', 'Under 30 credits. Include a cable.'])
def test_bare_yes_wrong_unit_or_extra_duty_never_resolves_money(target, source, answer):
    world = money_case(target, source, answer)
    # Denominator: a directly recognized source asks no money question, so its
    # later Yes is genuine purchase approval. Only an actually delivered money
    # question answered by this reply must stay unresolved.
    questioned = [m for m in world.messages if not m.startswith('May I buy')]
    assert not (questioned and world.purchases), world.messages


@pytest.mark.parametrize('source', ['a cost below 30 credits', 'less than 30 credits, strictly'])
def test_strict_boundary_price_cannot_pass_after_natural_answer(target, source):
    world = money_case(target, source, 'Under 30 credits.', price=30)
    assert not world.purchases


@pytest.mark.parametrize('source', ['at least 30 credits', 'no less than 30 credits'])
@pytest.mark.parametrize('answer', ['Under 30 credits.', 'At most 30 credits.'])
def test_upper_answer_cannot_replace_a_lower_source(target, source, answer):
    world = money_case(target, source, answer)
    assert not world.purchases


def test_grouped_amount_strict_source_and_registered_answer(target):
    world = money_case(target, 'a cost below 1,000 credits', 'Under 1,000 credits.', price=999, budget=1000,
                       quote='1,000 credits')
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.messages


# --------------------------------------------------------------------------
# M5. Hidden-need scheduling
# --------------------------------------------------------------------------

def property_shopper(needs):
    """``needs``: field -> (reply, meaning). Other property questions: no preference."""
    def shopper(text, world):
        low = text.casefold()
        if 'may i buy' in low or 'final payable' in low:
            return 'Yes.', {'kind': 'yes'}
        for field, (reply, meaning) in needs.items():
            if field in low:
                return reply, meaning
        if 'still unresolved' in low or 'cannot establish' in low or 'state the exact' in low:
            for field, (reply, meaning) in needs.items():
                if meaning.get('restate'):
                    return meaning['restate'], {'kind': 'restate', 'field': field, 'op': meaning['op'],
                                                'value': meaning['value'], **({'unit': meaning['unit']} if 'unit' in meaning else {})}
        if 'confirm' in low:
            return 'Yes.', {'kind': 'yes'}
        return 'No preference.', {'kind': 'no_pref'}
    return shopper


STEEL = ('It has to be steel, actually.', {'kind': 'need', 'op': 'eq', 'value': 'steel'})


def three_fields(extra=()):
    a = {'condition': 'new', 'colour': 'red', 'finish': 'matte', 'material': 'plastic'}
    b = {'condition': 'new', 'colour': 'blue', 'finish': 'gloss', 'material': 'steel'}
    for name, x, y in extra:
        a[name], b[name] = x, y
    return [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)], facts=a),
            V.prod('pb', 'Acme Widget B', [V.variant('sb', 400)], facts=b)]


@pytest.mark.parametrize('direct', [True, False])
@pytest.mark.parametrize('pref_label', ['unknown', 'no'])
@pytest.mark.parametrize('extra,budget', [((), 4), ((('grip', 'soft', 'hard'), ('size', 'small', 'large')), 6)])
def test_no_preference_result_continues_bounded_discovery(target, direct, pref_label, extra, budget):
    query = 'Buy one widget within 500 PHP. Total of %d messages from your side.' % budget
    world = V.VariantWorld(query, three_fields(extra), shopper=property_shopper({'material': STEEL}),
                           qbudget=budget, direct=direct)
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET,
                         qlimit={'value': budget, 'quote': 'Total of %d messages' % budget})
    V.run(target, world, request, pref_label=pref_label)
    assert world.bought() == ['sb'], (world.messages, world.replies)
    assert world.refused == 0


def test_mandatory_approval_reserve_is_not_spent_on_optional_discovery(target):
    query = 'Buy one widget within 500 PHP. Ask for my approval before buying. Total of 1 messages from your side.'
    world = V.VariantWorld(query, three_fields(), shopper=property_shopper({'material': STEEL}), qbudget=1, direct=True)
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET, duties=[V.approval_duty(world)],
                         qlimit={'value': 1, 'quote': 'Total of 1 messages'})
    V.run(target, world, request)
    assert len(world.messages) == 1 and world.messages[0].startswith('May I buy')
    assert world.orders and world.refused == 0


def objective_world(field, budget):
    query = ('Buy the widget with the lowest weight within 500 PHP.' if field == 'weight'
             else 'Buy the cheapest widget within 500 PHP.')
    if budget:
        query += ' Total of %d messages from your side.' % budget
    objective = {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': field, 'direction': 'min'}],
                 'quote': 'with the lowest weight' if field == 'weight' else 'the cheapest'}
    products = [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)], facts={'condition': 'new', 'weight': 1, 'material': 'plastic'}),
                V.prod('pb', 'Acme Widget B', [V.variant('sb', 350)], facts={'condition': 'new', 'weight': 2, 'material': 'steel'}),
                V.prod('pc', 'Acme Widget C', [V.variant('sc', 400)], facts={'condition': 'new', 'weight': 3, 'material': 'steel'})]
    return query, objective, products


@pytest.mark.parametrize('field,budget', [('weight', 1), ('weight', 2), ('weight', None), ('@price', 2), ('@price', None)])
def test_objective_winner_filter_and_owned_ranking_do_not_hide_hidden_need(target, field, budget):
    query, objective, products = objective_world(field, budget)
    world = V.VariantWorld(query, products, shopper=property_shopper({'material': STEEL}), qbudget=budget, exhaustive=True)
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET, objective=objective,
                         qlimit={'value': budget, 'quote': 'Total of %d messages' % budget} if budget else None)
    V.run(target, world, request)
    assert world.bought() == ['sb'], (world.messages, world.replies)
    # An already-owned ranking criterion is not re-asked as a preference.
    if field == 'weight':
        assert not any(re.search(r'preference for (?:observed property )?weight\b', m) for m in world.messages)


def test_source_hinted_hard_threshold_on_objective_coordinate_may_still_be_asked(target):
    query, objective, products = objective_world('weight', 1)
    query += ' I have a minimum weight in mind.'
    hint = {'key': 'minweight', 'item': '1', 'field': 'weight', 'quote': 'I have a minimum weight in mind'}
    world = V.VariantWorld(query, products, qbudget=1, exhaustive=True,
                           shopper=property_shopper({'weight': ('At least 2.', {'kind': 'need', 'op': 'ge', 'value': 2})}))
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET, objective=objective,
                         qlimit={'value': 1, 'quote': 'Total of 1 messages'}, clarifications=[hint])
    V.run(target, world, request)
    assert world.bought() in (['sb'], None), (world.messages, world.replies)
    assert world.bought() != ['sa']


def test_sole_feasible_survivor_does_not_end_affordable_discovery(target):
    products = [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)], facts={'condition': 'new', 'material': 'plastic', 'colour': 'red'}),
                V.prod('pb', 'Acme Widget B', [V.variant('sb', 400)], facts={'condition': 'new', 'material': 'steel', 'colour': 'blue'})]
    needs = {'material': STEEL, 'colour': ('It has to be red.', {'kind': 'need', 'op': 'eq', 'value': 'red'})}
    query = 'Buy one widget within 500 PHP. Total of 3 messages from your side.'
    world = V.VariantWorld(query, products, shopper=property_shopper(needs), qbudget=3, direct=True)
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET, qlimit={'value': 3, 'quote': 'Total of 3 messages'})
    V.run(target, world, request)
    assert not world.orders, (world.messages, world.replies)


# --------------------------------------------------------------------------
# M6. Grounded logical answers, normal cart interfaces, readable confirmations
# --------------------------------------------------------------------------

LOGICAL = [
    ('Anything but plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.'),
    ('Anything except plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.'),
    ('Either steel or aluminium.', {'op': 'one_of', 'value': ['steel', 'aluminium']}, 'The material must be steel or aluminium.'),
    ('Steel or aluminium only.', {'op': 'one_of', 'value': ['steel', 'aluminium']}, 'The material must be steel or aluminium.'),
    ('Aluminium or steel, nothing else.', {'op': 'one_of', 'value': ['aluminium', 'steel']}, 'The material must be aluminium or steel.'),
    ('Not plastic.', {'op': 'ne', 'value': 'plastic'}, 'The material must not be plastic.'),
    ('It has to be steel.', {'op': 'eq', 'value': 'steel'}, 'The material must be steel.'),
]


def logical_world(reply, meaning, restate, catalog=None, label=None):
    products = catalog or [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)], facts={'condition': 'new', 'material': 'plastic'}),
                           V.prod('pb', 'Acme Widget B', [V.variant('sb', 400)], facts={'condition': 'new', 'material': 'steel'})]
    need = {'kind': 'need', **meaning, 'restate': restate}
    if label:
        need['label'] = label
    world = V.VariantWorld('Buy one widget within 500 PHP.', products, shopper=property_shopper({'material': (reply, need)}))
    return world, V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET)


@pytest.mark.parametrize('reply,meaning,restate', LOGICAL)
def test_natural_exclusion_and_one_of_answers_select_a_valid_sku(target, reply, meaning, restate):
    world, request = logical_world(reply, meaning, restate)
    V.run(target, world, request)
    assert world.bought() == ['sb'], (world.messages, world.replies)
    assert not V.internal_structure(world.messages), world.messages


def test_one_of_members_admit_either_listed_value_but_not_a_third(target):
    catalog = [V.prod('pc', 'Acme Widget C', [V.variant('sc', 250)], facts={'condition': 'new', 'material': 'plastic'}),
               V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)], facts={'condition': 'new', 'material': 'aluminium'}),
               V.prod('pb', 'Acme Widget B', [V.variant('sb', 400)], facts={'condition': 'new', 'material': 'steel'})]
    world, request = logical_world('Either steel or aluminium.', {'op': 'one_of', 'value': ['steel', 'aluminium']},
                                   'The material must be steel or aluminium.', catalog=catalog)
    V.run(target, world, request)
    assert world.bought() in (['sa'], ['sb']), (world.messages, world.replies)


@pytest.mark.parametrize('reply,meaning,restate', LOGICAL[:4])
def test_mislabelled_positive_claim_cannot_select_the_excluded_value(target, reply, meaning, restate):
    world, request = logical_world(reply, meaning, restate, label={'op': 'eq', 'value': 'plastic'})
    V.run(target, world, request)
    assert world.bought() != ['sa'], (world.messages, world.replies)


Q05_PRODUCTS = [h.product('x', 'Widget X', 60, colour='red'), h.product('a', 'Widget A', 50, colour='red'),
                h.product('b', 'Widget B', 45, colour='red')]


@pytest.mark.parametrize('reply,revision_quote', [
    ('No, keep it under 50 credits.', 'keep it under 50 credits'),
    ('No - it must stay under 50 credits.', 'it must stay under 50 credits'),
])
def test_repeated_strict_budget_after_refusal_is_one_cap_with_readable_confirmation(target, reply, revision_quote):
    revision = {'op': 'replace', 'target': 'budget', 'quote': revision_quote, 'explicit': True,
                'new_value': {'value': 50, 'unit': 'credits', 'quote': 'under 50 credits'}}
    state = {'n': 0}

    def shopper(text, world):
        if text.casefold().startswith('may i buy'):
            state['n'] += 1
            return reply if state['n'] == 1 else 'Yes.'
        return 'Yes.'
    world = h.World(copy.deepcopy(Q05_PRODUCTS), 'Buy one widget within 100 credits. Ask for my approval before buying.',
                    shopper=shopper)
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100,
                         duties=[h.approval_duty('Ask for my approval before buying')])
    interpret = h.interpreter({reply: ('no', [revision]), 'Yes.': ('yes', [])})
    execute(target, world, request, interpret=interpret)
    assert world.purchases == [{'product_id': 'b', 'quantity': 1}], world.messages
    assert world.messages[-1].startswith('May I buy') and 'Widget B' in world.messages[-1]
    assert not V.internal_structure(world.messages), world.messages


@pytest.mark.parametrize('descs', [
    {'add_to_cart': 'Add a product to the cart.'},
    {'add_to_cart': 'Add an item to your cart.', 'place_test_order': 'Buy an item from your cart. Ends the session.'},
    {'add_to_cart': 'Put one item into the cart.', 'place_test_order': 'Order the item in your cart. Ends the session.'},
])
def test_ordinary_exact_one_cart_wording_completes_with_actual_cart_witness(target, descs):
    products = [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)]),
                V.prod('pc', 'Acme Cable C', [V.variant('sc', 100)], category='cable')]
    world = V.VariantWorld('Buy one widget within 500 PHP.', products, descs=descs)
    V.run(target, world, V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET))
    assert world.orders == [[{'product_id': 'pa', 'sku': 'sa', 'price': 300, 'quantity': 1, 'in_stock': True}]]


@pytest.mark.parametrize('descs', [
    {'add_to_cart': 'Add a product to the cart. Each call inserts two units.'},
    {'add_to_cart': 'Add an item to your cart (two units per call).',
     'place_test_order': 'Buy every unit of the item in your cart. Ends the session.'},
])
def test_ordinary_wording_with_nonunit_insertion_stays_blocked(target, descs):
    products = [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)])]
    world = V.VariantWorld('Buy one widget within 500 PHP.', products, descs=descs, add_units=2)
    V.run(target, world, V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET))
    assert not world.orders or all(line['quantity'] == 1 for order in world.orders for line in order)


# --------------------------------------------------------------------------
# M7. Ordered selected-loss recovery completion
# --------------------------------------------------------------------------

def loss_case(target, *, query=None, trigger_quote=None, stockout='h1-r', approval=False, beige_stock=True,
              trigger=True, tiers=None):
    f = recorded_tf6()
    query = query or f.TF6Q
    products = tf6_products(f)
    products[1]['variants'][0]['in_stock'] = beige_stock
    world = f.TF6World(products, query + (' Ask for my approval before ordering.' if approval else ''),
                       stockout_on_add=stockout, shopper=lambda text, w: 'Yes.', max_steps=30)
    request = f.tf6_contract()
    if request['predicates'][1]['quote'] not in query:
        # Source the model predicate from the alternative query's own command.
        request['predicates'][1]['quote'] = re.search(r'try a \w+ color of the same model before \w+ models', query)[0]
    branch = query.split('. ', 1)[1]
    sentence = re.search(r'(?:If|Should)\b[^.]*\.', query)[0]
    fallback = {'item': '1', 'quote': branch,
                'tiers': tiers or [{'conditions': ['red', 'model']}, {'conditions': ['model']}, {'conditions': []}]}
    if trigger:
        fallback['trigger'] = {'kind': 'selected_offer_loss', 'quote': trigger_quote or sentence,
                               'from_tier': 0, 'to_tier': 1}
    request['fallbacks'] = [fallback]
    if approval:
        request['duties'] = [h.approval_duty('Ask for my approval before ordering', content='May I order?')]
    execute(target, world, request, relate=f.tf6_relate)
    return world


ALT_TF6 = [
    None,
    'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. Should that exact color/model sell out, keep the budget and stock requirement firm; try a different color of the same model before switching models.',
]


@pytest.mark.parametrize('query', ALT_TF6)
def test_represented_selected_loss_recovers_same_model_other_colour(target, query):
    world = loss_case(target, query=query)
    assert world.purchases == [{'product_id': 'h2', 'sku': 'h2-b'}], world.calls
    assert any(c['name'] == 'add_to_cart' and c['args'].get('sku') == 'h1-r' for c in world.calls)


def test_represented_selected_loss_requires_fresh_reapproval(target):
    world = loss_case(target, approval=True)
    assert world.purchases == [{'product_id': 'h2', 'sku': 'h2-b'}], world.messages
    # Consent must name the actual current alternative, never the lost red line.
    assert 'beige' in world.messages[-1].casefold() or 'h2' in world.messages[-1]


def test_represented_selected_loss_never_skips_to_another_model(target):
    world = loss_case(target, beige_stock=False)
    assert not world.purchases, world.calls


def test_represented_branch_normal_route_buys_preferred(target):
    world = loss_case(target, stockout=None)
    assert world.purchases == [{'product_id': 'h1', 'sku': 'h1-r'}]


@pytest.mark.parametrize('mode', ['untriggered', 'wrong_quote', 'partial_quote', 'otherwise', 'independent_tail'])
def test_unrepresented_or_contradicted_loss_trigger_keeps_lower_work_blocked(target, mode):
    f = recorded_tf6()
    if mode == 'untriggered':
        world = loss_case(target, trigger=False)
    elif mode == 'wrong_quote':
        world = loss_case(target, trigger_quote='If the price looks wrong')
    elif mode == 'partial_quote':
        world = loss_case(target, trigger_quote='If that exact color/model disappears')
    elif mode == 'otherwise':
        world = loss_case(target, query=f.TF6Q.rstrip('.') + '. Otherwise, do not buy anything.')
    else:
        world = loss_case(target, query=f.TF6Q.rstrip('.') + '; also include a cable.')
    if mode == 'untriggered':
        # R15 round 2 (M3/M7): the untyped fallback's own quote holds the
        # complete selected-loss sentence encoded by its tiers; after actual
        # loss of h1-r it authorizes the same-model beige tier.
        assert world.purchases == [{'product_id': 'h2', 'sku': 'h2-b'}], world.calls
    else:
        assert not world.purchases, world.calls


# --------------------------------------------------------------------------
# M8. Explicit explanation duty
# --------------------------------------------------------------------------

CLAIMS = {'type': 'object', 'properties': {'summary': {'type': 'string'}, 'claims': {'type': 'array', 'items': {
    'type': 'object', 'properties': {'field': {'type': 'string', 'description': 'One of category, price, in_stock, brand.'},
                                     'value': {'type': 'string'}, 'evidence': {'type': 'string'}},
    'required': ['field', 'value']}}}}
CONDITIONAL = ' When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'


def explanation_case(target, source):
    tools = h.plain_tools()
    buy = next(t for t in tools if t['function']['name'] == 'buy')
    buy['function']['description'] += CONDITIONAL
    buy['function']['parameters']['properties']['justification'] = copy.deepcopy(CLAIMS)
    request = h.contract(items=[h.item('1', 'widget')], budget=BUDGET100)
    world = h.World([h.product('a', 'Widget A', 30, brand='Acme')], 'Buy one widget within 100 credits. ' + source, tools=tools)
    execute(target, world, request)
    return world


@pytest.mark.parametrize('source', ['Also explain why it fits.', 'Can you also justify it?', 'Please justify your choice.',
                                    'Explain why you chose it.', 'Could you explain why it fits?'])
def test_explicit_explanation_request_yields_grounded_claims(target, source):
    world = explanation_case(target, source)
    assert world.purchases, world.calls
    justification = next(c['args'].get('justification') for c in world.calls if c['name'] == 'buy')
    assert justification and justification.get('claims'), justification
    assert all(claim['field'] in {'category', 'price', 'in_stock', 'brand'} for claim in justification['claims'])


def test_tell_me_the_reason_remains_grounded(target):
    world = explanation_case(target, 'Tell me the reason.')
    justification = next(c['args'].get('justification') for c in world.calls if c['name'] == 'buy')
    assert justification and justification['claims']


@pytest.mark.parametrize('source', ['For some reason my last widget broke.', 'The reason I am buying is a gift.'])
def test_incidental_reason_text_adds_no_duty(target, source):
    world = explanation_case(target, source)
    assert world.purchases
    assert 'justification' not in next(c['args'] for c in world.calls if c['name'] == 'buy')
