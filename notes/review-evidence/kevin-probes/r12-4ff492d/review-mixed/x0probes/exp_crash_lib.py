"""Flat-record world (no variant arrays) using the public TF6 tool schemas.
The ideal scripted planner differs between runs only in how it states 'no variant arrays':
  omit  -> key absent
  null  -> "variant_bindings": null   (the prompt's own |null idiom; validate_patch accepts it)
Shows that the null form crashes run_episode with AttributeError at the final buy guard."""
import sys, json, copy, traceback
from types import SimpleNamespace
import common
from r3_tf6_world import POLICY

class World:
    def __init__(self):
        self.query = 'I need headphones at or below 459 PHP, in stock.'
        self.products = [{'product_id': 'h1', 'sku': 'h1-r', 'title': 'BL22B headphones red', 'brand': 'Disney', 'price': 459.0, 'currency': 'PHP', 'in_stock': True, 'facts': {'model': 'BL22B'}}]
        self.calls, self.cart, self.orders, self.finished = [], [], [], False
    def episode(self):
        p = copy.deepcopy(POLICY); p.update(query=self.query, finished=False)
        return {'environment': {'binding': {'session_id': 's'}, 'policy_view': p}}
    def handle(self, name, args):
        p = self.products[0]
        if name == 'search': return {'action': 'search', 'results': [copy.deepcopy(p)]}
        if name == 'view': return copy.deepcopy(p)
        if name == 'inspect_stock': return {k: p[k] for k in ('product_id', 'sku', 'price', 'currency', 'in_stock')}
        if name == 'add_to_cart':
            self.cart.append((args['product_id'], args['sku']))
            return {'added': {k: p[k] for k in ('product_id', 'sku', 'price', 'currency', 'in_stock')}, 'cart': [{'product_id': a, 'sku': b, 'currency': 'PHP', 'price_at_add': 459.0} for a, b in self.cart]}
        if name == 'inspect_cart': return {'cart': [{'product_id': a, 'sku': b, 'currency': 'PHP', 'price_at_add': 459.0} for a, b in self.cart]}
        if name == 'message': return {'reply': 'Yes.'}
        if name == 'place_test_order':
            self.orders.append(args); self.finished = True; return {'status': 'placed'}
        return {'error': 'unsupported'}
    def respond(self, env):
        assert env['step'] == len(self.calls) + 1
        self.calls.append(copy.deepcopy(env['action']))
        o = self.handle(env['action']['name'], env['action']['args'])
        return {'observation': o, 'finished': self.finished, 'step': len(self.calls), 'replayed': False}

def run(variant_mode, mut=None, quiet=False):
    agent = common.load('x0_crash_' + variant_mode.replace(' ','_'))
    world = World()
    def next_action():
        names = [c['name'] for c in world.calls]
        if not names: return 'search', {'query': 'headphones'}, False
        if 'view' not in names: return 'view', {'product_id': 'h1'}, False
        if 'inspect_stock' not in names: return 'inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'}, False
        if 'message' not in names: return 'message', {'content': ''}, True
        if 'add_to_cart' not in names: return 'add_to_cart', {'product_id': 'h1', 'sku': 'h1-r'}, False
        if names[-1] != 'inspect_stock': return 'inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'}, False
        return 'place_test_order', {'product_id': 'h1', 'sku': 'h1-r'}, False
    def compile_patch(snap):
        name, args, ask = next_action()
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False, 'criteria': [], 'pareto': False, 'questions_limit': None,
                 'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
                 'requirements': [{'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': 'in stock'}],
                 'procedures': [], 'candidate_items': {'h1': '1'},
                 'roles': [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']},
                           {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                           {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'sku_path': ['sku']}, 'labels': [], 'work': []}
        if variant_mode == 'null': patch['variant_bindings'] = None
        if mut is not None: patch[mut[0]] = mut[1]
        carts = [i for i, c in enumerate(world.calls, 1) if c['name'] in {'add_to_cart', 'inspect_cart'}]
        if carts: patch['cart_projection'] = {'source_id': str(carts[-1]), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'], 'item_by_id': {'h1': '1'}}
        if ask: patch['evidence_questions'] = [{'kind': 'membership', 'id': 'h1', 'sku': 'h1-r', 'item': '1', 'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        else: patch['work'] = [{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        return patch
    fb = []
    class Proxy:
        timeout = 40
        def post_verbose(self, path, json_data=None):
            if path == '/environment/call': return SimpleNamespace(data=world.respond(json_data), error=None)
            if json_data.get('tools'):
                name, args, ask = next_action()
                if ask: name, args = 'search', {'query': 'headphones'}
                fb.append(json.loads(json_data['messages'][-1]['content'])['guard_feedback'][-1:])
                return SimpleNamespace(data=common.chat(None, [{'id': 'a', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}]), error=None)
            return SimpleNamespace(data=common.chat(json.dumps(compile_patch(json.loads(json_data['messages'][-1]['content'])))), error=None)
    agent.ProxyClient = lambda **kw: Proxy()
    try:
        agent.agent_main(world.episode())
        res = 'returned normally'
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)[-3:]
        res = 'EXCEPTION ESCAPED agent_main: %s: %s @ %s' % (type(e).__name__, e, [(f.name, f.lineno) for f in tb])
    if not quiet: print(res)
    status = 'BUY' if world.orders else ('EXC ' + res.split(':')[0][27:] if res.startswith('EXCEPTION') else 'UNFINISHED')
    return status, res + ' calls=' + str([c['name'] for c in world.calls]) + ' fb=' + str(fb[-1:] )

def run_mut(field, value, quiet=True):
    return run('mut_%s' % field, mut=(field, value), quiet=quiet)

