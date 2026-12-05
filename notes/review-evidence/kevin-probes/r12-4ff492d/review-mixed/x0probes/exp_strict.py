"""Single plausible deviations from a valid initial TF6 patch: does LivePlan.apply reject the
WHOLE patch (raise) at step 0?  A rejected initial patch, twice, ends the episode at step 0
for any query containing before/after/must/only/do not/confirm/... (no bootstrap)."""
import copy, json, re
import common
from r3_tf6_world import POLICY
m = common.load('x0_strict')
Q = POLICY['query']
base = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False, 'criteria': [], 'pareto': False, 'questions_limit': None,
        'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
        'requirements': [{'id': 'price', 'item': '1', 'field': '@price', 'op': 'le', 'value': 459, 'unit': 'PHP', 'hard': True, 'source_id': 'query', 'quote': 'at or below 459 PHP'},
                         {'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': 'in stock'},
                         {'id': 'model', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'BL22B', 'hard': False, 'source_id': 'query', 'quote': 'BL22B'},
                         {'id': 'red', 'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'source_id': 'query', 'quote': 'red'}],
        'fallbacks': [{'item': '1', 'source_id': 'query', 'quote': 'try another color of the same model before changing models', 'tiers': [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}],
        'procedures': [], 'candidate_items': {},
        'roles': [{'tool': 'search', 'role': 'search', 'item': '1'}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}, {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']},
                  {'tool': 'inspect_cart', 'role': 'cart_view'}, {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
        'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']}, 'work': [{'tool_name': 'search', 'args': {'query': 'BL22B headphones'}, 'required': True, 'benefit': 1}]}
def dev(name, f):
    p = copy.deepcopy(base); f(p); return name, p
def set_(k, v): return lambda p: p.__setitem__(k, v)
cases = [
    dev('valid baseline', lambda p: None),
    dev('item_intents.kind singular "headphone"', lambda p: p['item_intents'][0].__setitem__('kind', 'headphone')),
    dev('item_intents.generic true', lambda p: p['item_intents'][0].__setitem__('generic', True)),
    dev('item_intents.item "headphones" (expected_quantities key "1")', lambda p: p['item_intents'][0].__setitem__('item', 'headphones')),
    dev('procedure quote paraphrased', lambda p: p.__setitem__('procedures', [{'identifier': 'keep_firm', 'required': True, 'source_id': 'query', 'quote': 'keep budget and stock firm'}])),
    dev('fallback cites an ungrounded/omitted requirement id', lambda p: p['fallbacks'][0]['tiers'][0]['conditions'].append('colour')),
    dev('criteria direction "desc"', set_('criteria', [{'field': '@price', 'direction': 'desc'}])),
    dev('money_unit null', set_('money_unit', None)),
    dev('budget "459" (string)', set_('budget', '459')),
    dev('requirements_complete "true" (string)', set_('requirements_complete', 'true')),
    dev('record_bindings null', set_('record_bindings', None)),
    dev('candidate_items null', set_('candidate_items', None)),
    dev('objective kind "constraints"', set_('objective', {'kind': 'constraints', 'scope': 'item', 'source_id': 'query', 'quote': 'I need headphones'})),
    dev('clauses: one clause misses the word "firm"', set_('clauses', [{'quote': Q.replace(' firm', ''), 'kind': 'hard', 'targets': ['price']}])),
    dev('clauses: complete but one non-unique quote "PHP" w/o span', set_('clauses', [{'quote': Q, 'kind': 'hard', 'targets': ['price']}, {'quote': 'red', 'kind': 'soft', 'targets': ['red']}])),
    dev('op "<=" instead of "le"', lambda p: p['requirements'][0].__setitem__('op', '<=')),
    dev('requirement quote paraphrased ("under 459 PHP")', lambda p: p['requirements'][0].__setitem__('quote', 'under 459 PHP')),
    dev('variant_bindings null', set_('variant_bindings', None)),
]
for name, p in cases:
    state = m.LivePlan(Q, POLICY['tools'], 'mixed_adaptive')
    try:
        state.apply(p, 0); r = 'accepted; constraint_diagnostics=%s' % (state.constraint_diagnostics or '[]')
    except Exception as e:
        r = 'WHOLE PATCH REJECTED (%s: %s)' % (type(e).__name__, str(e)[:90])
    print('%-62s %s' % (name, r))
print('bootstrap allowed for this query?', not re.search("\\b(?:before|after|first|must|only|do not|don't|then|until|prior|permission|consent|confirm|disclose|approval|approve|agree|acknowledge|authorization|ask|message)\\b", Q, re.I))
