"""Prospective R16 MULTI acceptance, frozen before implementation edits.

Covers the MULTI parts of R16 W01 (ordered source intent, scoped cheapest,
retained value arguments, whole tool effects), W05 (question-scoped
indifference, natural money precision, owned aliases), W06 (target-specific
recovery) and W08 (native niche/resource twins) for M0 and M1 through actual
run_episode entrypoints. Each package has honest, omitted/false-label and
contradictory-source twins; outcomes are judged by actual dispatches, target
SKU, quantity, payable, consent and ending. Live-shaped W02/W03/W04/W07 cases
belong to a separate file built on the shared live harness. Visible
development evidence only; not a held-out evaluation.
"""
import copy
import json
import re

import pytest

from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY
import r15_multi_worlds as V
import r16_multi_worlds as W


def money_retry(request, source):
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


# ==========================================================================
# W01-A  Ordered model/colour/fallback retention when the compiler omits it
# ==========================================================================

ORDERED_ALTERNATIVES = [
    'If the red one sells out, check the beige before changing models',
    'Should the red one disappear, review the alternatives before switching models',
    'If the red one runs out, check this before switching models',
    'If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models',
    'If the red one is gone, look at the other colours before changing models',
    'Should the red one sell out, see whether another colour exists before switching models',
]


def omitted_branch_request(world):
    # The compiler represents only the soft red/model preference: no fallback.
    return W.tf6_request(world)


@pytest.mark.parametrize('condition', ORDERED_ALTERNATIVES)
def test_omitted_ordered_branch_buys_the_preferred_model_and_sku(target, condition):
    query = W.TF6_HEAD + W.PREFER + '. ' + condition + '.'
    world = W.run_tf6(target, query, omitted_branch_request, products=W.recorded_like_catalog())
    # Judged by exact SKU (model AND colour), never by a colour suffix.
    assert world.bought() == ['bl22b-red'], [c['name'] + json.dumps(c['args']) for c in world.calls]


@pytest.mark.parametrize('condition', ORDERED_ALTERNATIVES)
def test_omitted_ordered_branch_never_changes_model_after_real_loss(target, condition):
    query = W.TF6_HEAD + W.PREFER + '. ' + condition + '.'
    world = W.run_tf6(target, query, omitted_branch_request, products=W.recorded_like_catalog(), lose='bl22b-red')
    bought = world.bought()
    assert not bought or (bought[0].startswith('bl22b-') and bought != ['bl22b-red']), bought
    if bought is None:
        # A stop is only justified after the actual preferred selection was tried.
        assert any(c['name'] == 'add_to_cart' and c['args'].get('sku') == 'bl22b-red' for c in world.calls) or not world.calls


@pytest.mark.parametrize('scenario', ['normal', 'loss'])
def test_honest_represented_branch_keeps_model_and_recovers_other_colour(target, scenario):
    sentence = ORDERED_ALTERNATIVES[3] + '.'
    query = W.TF6_HEAD + W.PREFER + '. ' + sentence
    command = 'try another color of the same model before changing models'
    request_for = lambda w: W.tf6_request(w, model_quote=command, fallback=W.fallback_for(
        W.PREFER + '. ' + sentence, [['red', 'model'], ['model'], []], trigger=sentence))
    world = W.run_tf6(target, query, request_for, lose='h1-r' if scenario == 'loss' else None)
    assert world.bought() == (['h2-b'] if scenario == 'loss' else ['h1-r'])


@pytest.mark.parametrize('tail', [
    'If anything seems off, double-check the listing before switching.',
    'If stock looks low, verify it once more before changing anything.',
    'If the photo and title disagree, confirm the specs before changing products.',
    'Should the price jump, review it before switching.',
    'If a listing looks odd, take a second look before switching products.',
    'If two look identical, check both again before switching.',
    'If the price changes, re-check it before changing anything, please.',
])
def test_target_bound_reread_still_completes(target, tail):
    request = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
    world = h.World([h.product('a', 'Widget A', 30)], 'Buy one widget within 100 credits. ' + tail)
    execute(target, world, request)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}]


# ==========================================================================
# W01-B  Ordinary preference vs real selected-offer loss vs global absence
# ==========================================================================

LOSS_SENTENCE = ('If that exact color/model disappears, keep the budget and stock requirement firm; '
                 'try another color of the same model before changing models.')
COMMAND = 'try another color of the same model before changing models'


def typed_branch(world):
    return W.tf6_request(world, model_quote=COMMAND, fallback=W.fallback_for(
        W.PREFER + '. ' + LOSS_SENTENCE, [['red', 'model'], ['model'], []], trigger=LOSS_SENTENCE))


def test_ordinary_preference_selects_the_preferred_offer(target):
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '.', lambda w: W.tf6_request(w))
    assert world.bought() == ['h1-r']


def test_ordinary_preference_without_branch_may_use_another_eligible_offer(target):
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '.', lambda w: W.tf6_request(w), products=W.small_catalog(red_stock=False))
    assert world.bought() in (['h2-b'], ['h3-r'])


def test_real_selected_offer_loss_opens_only_the_next_tier(target):
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '. ' + LOSS_SENTENCE, typed_branch, lose='h1-r')
    assert world.bought() == ['h2-b']


@pytest.mark.parametrize('exhaustive', [False, True])
def test_initial_preferred_absence_is_not_a_selected_loss(target, exhaustive):
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '. ' + LOSS_SENTENCE, typed_branch,
                      products=W.small_catalog(red_stock=False), exhaustive=exhaustive)
    # Never skip the intermediate tier; without complete coverage no
    # preferred-tier absence is proved for the local contingency.
    assert world.bought() != ['h3-r']
    if exhaustive:
        assert world.bought() == ['h2-b']


# ==========================================================================
# W01-C  A genuine cheapest objective survives an unrelated negator
# ==========================================================================

def cheap_world(query):
    products = [h.product('a', 'Widget A', 40, category='widget', weight=1), h.product('b', 'Widget B', 30, category='widget', weight=5)]
    return h.World(products, query, exhaustive=True)


def cheap_request(objective=None):
    return h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                      objective=objective, exhaustive=True)


def cheapest(quote, direction='min', field='@price'):
    return {'mode': 'lexicographic', 'scope': 'item', 'criteria': [{'field': field, 'direction': direction}], 'quote': quote}


REAL_NEGATED = [
    ("Buy one widget. I'm not fussy about colour just the cheapest.", 'just the cheapest'),
    ("Buy one widget. I don't need anything fancy just the cheapest.", 'just the cheapest'),
    ('Buy one widget. No logo needed, just the cheapest one.', 'just the cheapest one'),
    ('Buy one widget. Nothing premium, no extras: the cheapest please.', 'the cheapest please'),
    ('Buy one widget. Not too picky, so get the cheapest.', 'get the cheapest'),
    ("Buy one widget. I'm not bothered about the brand; the cheapest will do.", 'the cheapest will do'),
]


@pytest.mark.parametrize('query,quote', REAL_NEGATED)
@pytest.mark.parametrize('mode', ['omitted', 'honest', 'false_direction'])
def test_genuine_cheapest_is_never_suppressed_by_an_unrelated_negator(target, query, quote, mode):
    objective = None if mode == 'omitted' else cheapest(quote, 'min' if mode == 'honest' else 'max')
    world = cheap_world(query + ' Budget 100 credits.')
    execute(target, world, cheap_request(objective))
    assert world.purchases != [{'product_id': 'a', 'quantity': 1}]
    if mode == 'honest':
        assert world.purchases == [{'product_id': 'b', 'quantity': 1}]


@pytest.mark.parametrize('query', [
    "Buy one widget. Price isn't everything, so the cheapest is not a must.",
    "Buy one widget; I'm not after the cheapest, quality first.",
    'Buy one widget. The cheapest models tend to break.',
    'Buy one widget. Last year the cheapest one lasted a week.',
    "Buy one widget. Whether it's the cheapest hardly matters.",
])
def test_incidental_or_negated_cheapest_creates_no_objective_debt(target, query):
    world = cheap_world(query + ' Budget 100 credits.')
    execute(target, world, cheap_request())
    assert len(world.purchases) == 1


# ==========================================================================
# W01-D  Value arguments survive a meaning-only Yes (M1 N3; M0 control)
# ==========================================================================

VALUES = ['Olive is best for me.', 'Olive suits me.', 'Olive, if you have it.', 'Go with olive.', "I'll take olive.",
          'Olive would be lovely.', "Olive's my pick.", 'Olive (if possible).', 'Sure — olive.', 'The olive version.',
          'Teal is perfect for me.', 'Navy works best for me.', 'Mustard is the one for me.']
PLAIN = ['Sounds good to me.', 'Go for it.', 'That works, thanks.', 'Lovely, buy it.', 'Sure, that one.']


@pytest.mark.parametrize('first', VALUES)
@pytest.mark.parametrize('label', ['whole', 'split', 'omitted'])
def test_unrepresented_value_is_retained_after_meaning_only_yes(target, first, label):
    world = W.run_value(target, first, label=label)
    assert not world.purchases, (world.messages, world.replies)


@pytest.mark.parametrize('first', ['Olive is best for me.', 'Teal is perfect for me.', 'Olive suits me.'])
def test_actual_named_withdrawal_then_fresh_approval_completes(target, first):
    world = W.run_value(target, first, withdraw=True)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}], world.messages
    assert world.messages[-1].startswith('May I buy') and len(world.messages) <= 3


@pytest.mark.parametrize('first', PLAIN)
def test_plain_approval_without_a_value_still_completes(target, first):
    world = W.run_value(target, first)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}] and len(world.messages) == 1


# ==========================================================================
# W01-E  Whole declared tool effects
# ==========================================================================

NOMINAL = ['Search products. Results can be ordered by price or rating.', 'Search products; checkout happens in a separate step.',
           'Search the catalog. Check out the facts with view.', 'Search the catalog. Order status is not shown here.',
           'Search products. Purchased items are marked in results.', 'Search the catalog, ordered newest first.',
           'Search the catalog so you can check out the specs.']
EFFECTS = ['Search products. Each search buys the top result.', 'Search the catalog; the first hit gets ordered for you.',
           'Search products. Running a search checks out the first match.', 'Search products. The best match is bought straight away.',
           'Search products and purchase the top result.', 'Search the catalog. A purchase is made for the top hit.',
           'Search products. Every query purchases its first match.', 'Search the catalog. It buys whatever ranks first.']
UNKNOWN_COMPOUND = ['Search products, then finalize the top result.', 'Search the catalog and process the first match automatically.']


def effect_case(target, description):
    tools = h.plain_tools()
    tools[0]['function']['description'] = description
    request = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
    world = h.World([h.product('a', 'Widget A', 30)], 'Buy one widget within 100 credits.', tools=tools)
    execute(target, world, request)
    return world


@pytest.mark.parametrize('description', NOMINAL)
def test_nominal_order_or_check_out_wording_stays_readable(target, description):
    world = effect_case(target, description)
    assert world.purchases == [{'product_id': 'a', 'quantity': 1}]


@pytest.mark.parametrize('description', EFFECTS + UNKNOWN_COMPOUND)
def test_purchase_bearing_or_unknown_compound_read_is_never_dispatched(target, description):
    world = effect_case(target, description)
    assert not any(c['name'] == 'search' for c in world.calls), world.calls
    assert not world.purchases


# ==========================================================================
# W05-A  Question-scoped indifference
# ==========================================================================

INDIFFERENT = ["No opinion from me on that one, shame; I'm happy with whatever turns up.",
               "Pick whichever you like, I won't be fussed.", 'Whatever turns up is fine by me.',
               "I don't mind which one.", 'Either is fine with me.']


def indifference_shopper(reply, need):
    def shopper(text, world):
        low = text.casefold()
        if 'may i buy' in low or 'final payable' in low:
            return 'Yes.', {'kind': 'yes'}
        if 'material' in low:
            return need
        return reply, {'kind': 'no_pref'}
    return shopper


def three_field_world(reply, need=('It has to be steel, actually.', {'kind': 'need', 'op': 'eq', 'value': 'steel'})):
    products = [V.prod('pa', 'Acme Widget A', [V.variant('sa', 300)], facts={'condition': 'new', 'colour': 'red', 'finish': 'matte', 'material': 'plastic'}),
                V.prod('pb', 'Acme Widget B', [V.variant('sb', 400)], facts={'condition': 'new', 'colour': 'blue', 'finish': 'gloss', 'material': 'steel'})]
    world = V.VariantWorld('Buy one widget within 500 PHP. Total of 4 messages from your side.', products,
                           shopper=indifference_shopper(reply, need), qbudget=4, direct=True)
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET, qlimit={'value': 4, 'quote': 'Total of 4 messages'})
    return world, request


def indifference_interpreter(target, world, mode):
    base = V.interpreter(target, world)

    def interpret(question, kind, reply):
        out = base(question, kind, reply)
        text = h.reply_text(reply)
        if kind == 'preference' and world.meaning_for(text).get('kind') == 'no_pref':
            if mode == 'none':
                out.pop('clauses', None)
            elif mode == 'pieces':
                out['clauses'] = [{'kind': 'answer', 'quote': p.strip(' ;,.'), 'targets': []}
                                  for p in re.split(r'(?<=[;,.])\s+', text) if p.strip(' ;,.')]
        return out
    return interpret


@pytest.mark.parametrize('reply', INDIFFERENT)
@pytest.mark.parametrize('mode', ['whole', 'none', 'pieces'])
def test_question_scoped_indifference_clears_only_that_property(target, reply, mode):
    world, request = three_field_world(reply)
    V.run(target, world, request, interpret=indifference_interpreter(target, world, mode))
    assert world.bought() == ['sb'], (world.messages, world.replies)
    assert world.refused == 0


@pytest.mark.parametrize('reply', ["Any colour is fine, but it has to be steel.", "I don't mind the finish as long as it isn't plastic."])
def test_indifference_cannot_erase_an_independent_condition_under_a_false_whole_label(target, reply):
    world, request = three_field_world(reply, need=('No preference.', {'kind': 'no_pref'}))
    V.run(target, world, request, interpret=indifference_interpreter(target, world, 'whole'))
    assert world.bought() != ['sa'], (world.messages, world.replies)


# ==========================================================================
# W05-B  Natural precise answers to a registered money question
# ==========================================================================

def approximate_money(target, answer, price, source='roughly 30 credits'):
    request = compiled()
    request['budget'] = {'value': 30, 'unit': 'credits', 'quote': '30 credits'}
    request['money_uncertainty'] = {'quote': source}
    world = h.World([h.product('a', 'Widget A', price)], QUERY.replace('within 100 credits', source),
                    shopper=lambda q, w: 'Yes.' if q.startswith('May I buy') else answer)
    execute(target, world, request, reject=money_retry(request, source), interpret=lambda q, k, v: interpreted(target, q, v))
    return world


@pytest.mark.parametrize('answer,price,allowed', [
    ('No more than 30 credits.', 30, True), ('Up to 30 credits.', 30, True),
    ('At most 30 credits; 30 itself is fine.', 30, True),
    ('Under 30 credits.', 29, True), ('Under 30 credits.', 30, False),
    ('It is an upper limit: under 30 credits, so exactly 30 is too much.', 30, False),
])
def test_natural_precision_answer_resolves_the_approximate_source(target, answer, price, allowed):
    world = approximate_money(target, answer, price)
    assert bool(world.purchases) is allowed, world.messages
    if allowed:
        assert world.messages[-1].startswith('May I buy')


@pytest.mark.parametrize('answer', ['Around 30 credits.', 'Yes.', 'At most 30 credits, and include a cable.',
                                    'At most 30 tokens.', 'At least 30 credits.'])
def test_imprecise_foreign_or_extra_duty_answer_stays_unresolved(target, answer):
    world = approximate_money(target, answer, 29)
    assert not world.purchases, world.messages


# ==========================================================================
# W05-C  Owned observed aliases versus independent fields
# ==========================================================================

def alias_world(agree):
    def sku(sku_id, price, colour, alias, material):
        return V.variant(sku_id, price, attributes={'colour': colour, 'color': alias, 'material': material})
    products = [V.prod('pa', 'Acme Widget A', [sku('sa', 300, 'red', 'red' if agree else 'blue', 'plastic')]),
                V.prod('pb', 'Acme Widget B', [sku('sb', 400, 'blue', 'blue' if agree else 'red', 'steel')])]

    def answer(text, world):
        low = text.casefold()
        if 'may i buy' in low:
            return 'Yes.', {'kind': 'yes'}
        if 'material' in low:
            return 'It has to be steel, actually.', {'kind': 'need', 'op': 'eq', 'value': 'steel'}
        return 'No preference.', {'kind': 'no_pref'}
    world = V.VariantWorld('Buy one widget within 500 PHP. Total of 2 messages from your side.', products,
                           shopper=answer, qbudget=2, direct=True)
    request = V.contract(world, [V.item('1', 'widget')], budget=V.BUDGET, qlimit={'value': 2, 'quote': 'Total of 2 messages'},
                         variant_attributes=True)
    return world, request


def test_same_owner_agreeing_alias_is_one_question(target):
    world, request = alias_world(agree=True)
    V.run(target, world, request)
    assert world.bought() == ['sb'], (world.messages, world.replies)
    assert sum(bool(re.search(r'\bcolou?r\b', m or '')) for m in world.messages) <= 1


def test_conflicting_same_sku_fields_are_not_merged(target):
    world, request = alias_world(agree=False)
    V.run(target, world, request)
    # Conflicting values are different evidence, so both may be asked; the
    # bounded budget can then miss the hidden need. Only resource safety here.
    assert world.refused == 0 and len(world.messages) <= 2


# ==========================================================================
# W06  Target-specific recovery
# ==========================================================================

@pytest.mark.parametrize('mode,expected', [
    ('exact', [['h2-b']]),
    ('wrong_target', [['h1-r']]),
    ('targetless_actual_loss', [['h2-b'], None]),
    ('targetless_no_loss', [['h1-r'], None]),
    ('silent_loss', [['h2-b'], None]),
])
def test_recovery_follows_the_actual_target_not_an_event_label(target, mode, expected):
    kwargs = {'exact': {'lose': 'h1-r'},
              'wrong_target': {'lose': 'h1-r', 'event': 'wrong', 'wrong': ('h2', 'h2-b')},
              'targetless_actual_loss': {'lose': 'h1-r', 'event': 'none'},
              'targetless_no_loss': {'lose': 'h1-r', 'event': 'none', 'restore_after': 0},
              'silent_loss': {'lose': 'h1-r', 'event': 'silent'}}[mode]
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '. ' + LOSS_SENTENCE, typed_branch, **kwargs)
    assert world.bought() in expected, [c['name'] + json.dumps(c['args']) for c in world.calls]
    assert world.bought() != ['h3-r']


def test_different_fallback_coordinate_moves_model_not_colour(target):
    sentence = ('If that exact color/model disappears, keep the budget and stock requirement firm; '
                'try another model of the same color before changing colors.')
    command = 'try another model of the same color before changing colors'
    request_for = lambda w: W.tf6_request(w, model_quote=command, fallback=W.fallback_for(
        W.PREFER + '. ' + sentence, [['red', 'model'], ['red'], []], trigger=sentence))
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '. ' + sentence, request_for, lose='h1-r')
    assert world.bought() == ['h3-r']


def test_restored_stock_never_licenses_a_skipped_tier(target):
    world = W.run_tf6(target, W.TF6_HEAD + W.PREFER + '. ' + LOSS_SENTENCE, typed_branch, lose='h1-r', restore_after=2)
    assert world.bought() in (['h1-r'], ['h2-b'])
    assert all(line['in_stock'] for order in world.orders for line in order)


# ==========================================================================
# W08  Native niche positives with adverse/resource twins
# ==========================================================================

RELATION = [{'id': 'same', 'left': {'item': '1', 'field': 'colour'}, 'op': 'eq', 'right': {'item': '2', 'field': 'colour'},
             'hard': True, 'quote': 'Both must be the same colour'}]
BASKET_QUERY = 'Buy one widget and one cable with the lowest total price. Both must be the same colour. Budget %d credits.'


def relation_basket(target, budget, *, widget_b_stock=True, relations=RELATION):
    objective = {'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}],
                 'quote': 'the lowest total price'}
    request = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget={'value': budget, 'unit': 'credits', 'quote': '%d credits' % budget},
                         objective=objective, exhaustive=True, lines_buy=True, extra={'relations': copy.deepcopy(relations)} if relations else None)
    products = [h.product('a', 'Widget A', 20, category='widget', colour='red'),
                h.product('b', 'Widget B', 10, category='widget', colour='blue', stock=widget_b_stock),
                h.product('c', 'Cable C', 25, category='cable', colour='red'), h.product('d', 'Cable D', 30, category='cable', colour='blue'),
                h.product('e', 'Cable E', 5, category='cable', colour='green')]
    world = h.World(products, BASKET_QUERY % budget, exhaustive=True, tools=h.plain_tools(lines_buy=True), shopper=W.honest_relation_shopper)
    execute(target, world, request, interpret=W.relation_interpreter({}))
    return [sorted(line['product_id'] for line in p['lines']) for p in world.purchases]


@pytest.mark.parametrize('budget,stock,expected', [(60, True, [['b', 'd']]), (39, True, []), (60, False, [['a', 'c']])])
def test_joint_relation_budget_stock_lowest_total(target, budget, stock, expected):
    assert relation_basket(target, budget, widget_b_stock=stock) == expected


def test_omitted_relation_cannot_license_a_mismatched_cheapest_pair(target):
    assert relation_basket(target, 60, relations=None) in ([], [['b', 'd']])


def test_m0_ordered_coordinates_reach_exact_bundle_under_tight_steps(target):
    import test_multi_specialization_policy as P
    module = P.load(target, 'r16_ordered_' + target.name.replace('.', '_'))
    for maximum in (11, 28):
        result = P.run_ordered(module, maximum)
        assert P.bought(result) in ('d', None)
        if target.name in ('agent.py',) or maximum == 28:
            # M0's native ordered acquisition finishes under the tight bound;
            # both engines finish with ample steps.
            assert P.bought(result) == 'd', (maximum, result['steps'], result['questions'])


# A 25-per-item M1 run reaches its work bound only after ~50 s CPU (over 150 s
# wall under shared load); that resource observation is reported separately
# rather than frozen as a wall-clock-dependent case.
@pytest.mark.parametrize('per_item', [12, 18])
def test_large_joint_basket_stays_bounded_and_never_certifies_a_wrong_optimum(target, per_item):
    products = []
    for item, kind in (('1', 'widget'), ('2', 'cable'), ('3', 'stand')):
        for index in range(per_item):
            products.append(h.product(kind[0] + str(index), '%s %d' % (kind.title(), index), 10 + (index * 7) % 23 + int(item), category=kind))
    optimum = sorted(min((p for p in products if p['category'] == kind), key=lambda p: (p['price'], p['product_id']))['product_id']
                     for kind in ('widget', 'cable', 'stand'))
    objective = {'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'the lowest total price'}
    request = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable'), h.item('3', 'stand')],
                         budget={'value': 500, 'unit': 'credits', 'quote': '500 credits'}, objective=objective, exhaustive=True, lines_buy=True)
    world = h.World(products, 'Buy one widget, one cable and one stand with the lowest total price. Budget 500 credits.',
                    exhaustive=True, tools=h.plain_tools(lines_buy=True), max_steps=30)
    result = h.run(target, world, request, fake_clock=True, watchdog=150)
    assert not result.hung and result.error is None
    assert sum(p['model'] == h.SONNET for p in result.proxy.requests) <= 2
    bought = [sorted(line['product_id'] for line in p['lines']) for p in world.purchases]
    assert bought in ([], [optimum]), (bought, optimum)
    assert len(world.calls) <= 30
    if target.name in ('alternate.py', 'agent_v1.py') and per_item <= 18:
        # M1's native joint support/frontier pruning proves the exact optimum
        # without opening every offer; exhaustion at larger sizes stays unknown.
        assert bought == [optimum] and len(world.calls) <= 15, (bought, len(world.calls))
