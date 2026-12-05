"""Public TF5 request + exact public TF5 tool schemas; small synthetic monitor catalog.
Ideal scripted planner (supplies criteria/pareto/objective, membership questions answered
'Yes', views every product, inspects stock). Search returns the REAL recorded shape
{action, results:[...]} (no complete/total) -- as in the public recording.  With
--complete the fixture injects the team's completeness flags instead."""
import sys, json, copy
from types import SimpleNamespace
import common
EP = json.load(open('/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json'))['episode']
POLICY = EP['bootstrap']['policy_view']

class World:
    def __init__(self, complete=False):
        self.complete = complete
        self.query = POLICY['query']
        self.products = [
            {'product_id': 'm1', 'title': 'Gaming monitor 27in 165Hz', 'brand': 'A', 'facts': {'category': 'Monitors', 'refresh_rate': 165, 'screen_size': 27}, 'variants': [{'sku': 'm1-a', 'price': 12000.0, 'currency': 'PHP', 'in_stock': True}]},
            {'product_id': 'm2', 'title': 'Gaming monitor 24in 144Hz', 'brand': 'B', 'facts': {'category': 'Monitors', 'refresh_rate': 144, 'screen_size': 24}, 'variants': [{'sku': 'm2-a', 'price': 12500.0, 'currency': 'PHP', 'in_stock': True}]},
            {'product_id': 'm3', 'title': 'Gaming monitor 32in 240Hz', 'brand': 'C', 'facts': {'category': 'Monitors', 'refresh_rate': 240, 'screen_size': 32}, 'variants': [{'sku': 'm3-a', 'price': 12599.0, 'currency': 'PHP', 'in_stock': True}]},
        ]
        self.cart, self.calls, self.orders = [], [], []
        self.finished = False
    def episode(self):
        policy = copy.deepcopy(POLICY); policy['finished'] = False
        return {'environment': {'binding': {'session_id': 'tf5-offline'}, 'policy_view': policy}}
    def variant(self, pid, sku):
        p = next((p for p in self.products if p['product_id'] == pid), None)
        return p, next((v for v in (p or {}).get('variants', []) if v['sku'] == sku), None)
    def handle(self, name, args):
        if name in {'search', 'filter'}:
            rows = [{'product_id': p['product_id'], 'title': p['title'], 'brand': p['brand'], **v} for p in self.products for v in p['variants']]
            out = {'action': name, 'results': rows}
            if self.complete: out.update(returned=len(rows), total=len(rows), complete=True)
            return out
        if name == 'view':
            return copy.deepcopy(next(p for p in self.products if p['product_id'] == args['product_id']))
        if name == 'inspect_stock':
            p, v = self.variant(args['product_id'], args['sku']); return {'product_id': p['product_id'], **v}
        if name == 'inspect_cart':
            return {'cart': [{'product_id': l[0], 'sku': l[1], 'currency': 'PHP', 'price_at_add': self.variant(*l)[1]['price']} for l in self.cart]}
        if name == 'add_to_cart':
            self.cart.append((args['product_id'], args['sku']))
            return {'added': {'product_id': args['product_id'], **self.variant(args['product_id'], args['sku'])[1]}, 'cart': self.handle('inspect_cart', {})['cart']}
        if name == 'message':
            return {'reply': 'Yes.'}
        if name == 'place_test_order':
            self.orders.append(args); self.finished = True
            return {'status': 'placed', 'order': {'target': args}}
        return {'error': 'unsupported'}
    def respond(self, env):
        assert env['step'] == len(self.calls) + 1, (env['step'], len(self.calls))
        self.calls.append(copy.deepcopy(env['action']))
        obs = self.handle(env['action']['name'], env['action']['args'])
        return {'observation': obs, 'finished': self.finished, 'step': len(self.calls), 'replayed': False}

def run(complete):
    agent = common.load('x0_tf5_%d' % complete)
    world = World(complete)
    q = world.query
    def next_action():
        names = [c['name'] for c in world.calls]
        if not world.calls: return 'search', {'query': 'gaming monitor'}, None
        viewed = {c['args']['product_id'] for c in world.calls if c['name'] == 'view'}
        for p in world.products:
            if p['product_id'] not in viewed: return 'view', {'product_id': p['product_id']}, None
        asked = {c['args']['content'] for c in world.calls if c['name'] == 'message'}
        for p in world.products:
            if not any(p['product_id'] in a for a in asked): return 'message', {'content': ''}, p
        if not world.cart: return 'add_to_cart', {'product_id': 'm3', 'sku': 'm3-a'}, None
        if names[-1] != 'inspect_stock': return 'inspect_stock', {'product_id': 'm3', 'sku': 'm3-a'}, None
        return 'place_test_order', {'product_id': 'm3', 'sku': 'm3-a'}, None
    def compile_patch(snapshot):
        name, args, ask = next_action()
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': None, 'money_unit': 'PHP', 'same_seller': False,
                 'criteria': [{'field': 'refresh_rate', 'direction': 'max'}, {'field': 'screen_size', 'direction': 'max'}, {'field': '@price', 'direction': 'min'}], 'pareto': True, 'questions_limit': None,
                 'objective': {'kind': 'attributes', 'scope': 'item', 'source_id': 'query', 'quote': 'do not choose an option that is strictly worse than another available gaming monitor on refresh rate, screen size, and price'},
                 'item_intents': [{'item': '1', 'kind': 'gaming monitor', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'Want a gaming monitor'}],
                 'requirements': [{'id': 'stock', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'source_id': 'query', 'quote': 'in stock'}],
                 'procedures': [], 'candidate_items': {p['product_id']: '1' for p in world.products},
                 'roles': [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'filter', 'role': 'search', 'item': '1'}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}, {'tool': 'compare', 'role': 'compare'},
                           {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                           {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': None}, 'labels': [], 'work': []}
        if world.calls:
            patch.update(coverage_complete=True, coverage_evidence={'source_id': '1', 'quote': 'search', 'item': '1', 'seen_ids': [p['product_id'] for p in world.products]})
        carts = [i for i, c in enumerate(world.calls, 1) if c['name'] in {'add_to_cart', 'inspect_cart', 'remove_from_cart'}]
        if carts: patch['cart_projection'] = {'source_id': str(carts[-1]), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'], 'item_by_id': {p['product_id']: '1' for p in world.products}}
        if ask: patch['evidence_questions'] = [{'kind': 'membership', 'id': ask['product_id'], 'sku': ask['variants'][0]['sku'], 'item': '1', 'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        else: patch['work'] = [{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        return patch
    fb = []
    class Proxy:
        timeout = 40
        def post_verbose(self, path, json_data=None):
            if path == '/environment/call': return SimpleNamespace(data=world.respond(json_data), error=None)
            if json_data.get('tools'):
                name, args, ask = next_action()
                if ask: name, args = 'search', {'query': 'gaming monitor'}
                snap = json.loads(json_data['messages'][-1]['content']); fb.append(snap['guard_feedback'][-1:] if snap['guard_feedback'] else [])
                return SimpleNamespace(data=common.chat(None, [{'id': 'a', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}]), error=None)
            snap = json.loads(json_data['messages'][-1]['content'])
            return SimpleNamespace(data=common.chat(json.dumps(compile_patch(snap))), error=None)
    agent.ProxyClient = lambda **kw: Proxy()
    tele = []
    agent.run_episode(world.episode(), telemetry=tele)
    print('TF5 complete_flag_injected=%d -> %s  env_steps=%d calls=%s' % (complete, 'BUY ' + world.orders[-1]['sku'] if world.orders else 'UNFINISHED', len(world.calls), [c['name'] for c in world.calls]))
    print('   last guard feedback:', fb[-1] if fb else None, '| episode:', [r.get('outcome') for r in tele if r['event'] == 'episode'])

run(False); run(True)
