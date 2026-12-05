"""Direct fuzz of LivePlan.observe/guard/context-type helpers with odd but legal observation shapes."""
import json, copy, traceback
import common
from r3_tf6_world import POLICY
m = common.load('x0_fuzz')
tools = POLICY['tools']
patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False, 'criteria': [], 'pareto': False, 'questions_limit': 2,
         'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
         'requirements': [], 'procedures': [], 'candidate_items': {},
         'roles': [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']},
                   {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                   {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
         'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
         'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': None}}
weird = [None, '', 'Error: unknown tool', 123, 1.5, True, [], [1, 2], {'error': 'invalid arguments'}, {'error': {'code': 'out_of_budget', 'message': 'question budget exceeded'}},
         {'results': None}, {'results': [None, 1, 'x']}, {'product_id': None}, {'product_id': ['a']}, {'product_id': {'x': 1}}, {'variants': 'none'}, {'variants': [{'sku': None}]},
         {'product_id': 'h1', 'variants': [{'sku': 'a', 'price': 'NaN', 'currency': 'PHP', 'in_stock': 'yes'}]}, {'product_id': 'h1', 'variants': [{'sku': 'a', 'price': '1e400', 'currency': 'PHP'}]},
         {'product_id': 'h1', 'variants': [{'sku': 'a', 'price': 'Infinity', 'currency': 'PHP'}]}, {'product_id': 'h1', 'price': '₱459', 'currency': None},
         {'reply': None}, {'reply': ['Yes']}, {'reply': {'text': 'Yes', 'extra': 1}}, json.dumps({'reply': 'Yes.'}), '{"broken json', {'a': {'b': {'c': {'d': {'e': {'f': {'g': {'h': {'i': {'j': {'k': {'l': {'m': {'n': 1}}}}}}}}}}}}}}]
fails = []
for tool, args in [('search', {'query': 'x'}), ('view', {'product_id': 'h1'}), ('inspect_stock', {'product_id': 'h1', 'sku': 'a'}), ('inspect_cart', {}), ('add_to_cart', {'product_id': 'h1', 'sku': 'a'}), ('message', {'content': 'Is it ok?'}), ('place_test_order', {'product_id': 'h1', 'sku': 'a'})]:
    for obs in weird:
        state = m.LivePlan(POLICY['query'], tools, 'mixed_adaptive')
        catalog = m.ToolCatalog(tools)
        try:
            state.apply(copy.deepcopy(patch), 0)
        except Exception as e:
            print('patch failed', e); raise
        step = 0
        try:
            for prior_tool, prior_args, prior_obs in [('view', {'product_id': 'h1'}, {'product_id': 'h1', 'title': 'BL22B headphones', 'variants': [{'sku': 'a', 'price': 459, 'currency': 'PHP', 'in_stock': True, 'options': 'red'}]})]:
                step += 1
                state.observe(prior_obs, prior_tool, prior_args, step, state.role(prior_tool, prior_args), catalog)
            step += 1
            state.observe(copy.deepcopy(obs), tool, args, step, state.role(tool, args), catalog)
            for t, a in [('place_test_order', {'product_id': 'h1', 'sku': 'a'}), ('add_to_cart', {'product_id': 'h1', 'sku': 'a'}), ('message', {'content': 'Buy?'})]:
                state.guard(t, a, steps_left=10)
            state.candidate_views(); state.question_inventory(); state.reserve_plan(); state.search_capabilities()
            state.apply(copy.deepcopy({k: v for k, v in patch.items() if k not in {'requirements'}}), step)
        except Exception as e:
            tb = traceback.extract_tb(e.__traceback__)[-1]
            fails.append((tool, repr(obs)[:60], type(e).__name__, str(e)[:80], tb.name, tb.lineno))
print('cases', 7 * len(weird), 'uncaught exceptions', len(fails))
for f in fails: print(' ', f)
