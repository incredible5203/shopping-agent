"""TF6-shaped recovery world with the exact recorded tool schemas/descriptions (public fixture TF6-recovery-200000.json)
and recorded observation shapes: variants on view, add_to_cart(product_id, sku) without quantity, cart rows without
quantity/total, market_event stockout on insertion (the red BL22B), place_test_order(product_id, sku), message(content).
The shopper reply comes back as the message tool's observation ({"reply": ...}). No message limit, no approval duty.
Ideal scripted models for X0 (planner patches + actor tool calls) and X1 (transaction proposals). Offline."""
import copy, json
from types import SimpleNamespace
from common7 import PUBLIC, load, env, install, X0, X1

FIX = PUBLIC / 'trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json'
POLICY = json.loads(FIX.read_text())['episode']['bootstrap']['policy_view']
QUERY = POLICY['query']
DESC = {t['function']['name']: t['function']['description'] for t in POLICY['tools']}
TITLE = 'Disney BL22B Bluetooth headset for girls with long battery life'
COLORS = [('6654650946622172303', '4547174329-4', 'red'), ('3704520688053462282', '4547174329-3', 'beige'),
          ('4008658606009138692', '4547174329-6', 'pink'), ('5385691996415878697', '4547174329-5', 'kuromi')]
OTHER = [('2760706967563628011', '106744103-6', 'LED Light F15 Wired Gaming earphones', 300.0)]


class TF6Env:
    def __init__(self, membership='Yes.', stockout_on_add=True):
        self.membership_reply, self.stockout_on_add = membership, stockout_on_add
        self.stock = {sku: True for _, sku, _ in COLORS}
        self.cart, self.calls, self.requests = [], [], []
        self.finished, self.bought = False, []
        self.viewed, self.inspected, self.asked = {}, {}, {}
        self.replies, self.planner_calls, self.actor_calls, self.model_calls = [], 0, 0, 0
        self.cart_step = 0

    def episode(self):
        return {'environment': {'binding': {'session_id': 'tf6'}, 'policy_view': {'query': QUERY, 'tools': copy.deepcopy(POLICY['tools']),
                'max_steps': POLICY['max_steps'], 'opening': None, 'finished': False}}}

    def row(self, pid):
        return next(c for c in COLORS if c[0] == pid)

    def respond(self, envelope):
        name, args = envelope['action']['name'], envelope['action']['args']
        assert envelope['step'] == len(self.calls) + 1
        self.calls.append(copy.deepcopy(envelope['action']))
        step = len(self.calls)
        if name == 'search':
            results = [{'brand': 'Disney', 'currency': 'PHP', 'in_stock': self.stock[sku], 'price': 459.0, 'product_id': p, 'sku': sku, 'title': TITLE} for p, sku, _ in COLORS]
            results += [{'brand': None, 'currency': 'PHP', 'in_stock': True, 'price': price, 'product_id': p, 'sku': sku, 'title': t} for p, sku, t, price in OTHER]
            data = {'action': 'search', 'results': results, 'returned': len(results)}
        elif name == 'view':
            p, sku, color = self.row(args['product_id'])
            self.viewed[p] = step
            data = {'brand': 'Disney', 'facts': {'condition': 'new', 'model': 'bl22b'}, 'product_id': p, 'title': TITLE,
                    'variants': [{'currency': 'PHP', 'in_stock': self.stock[sku], 'options': color, 'price': 459.0, 'sku': sku}]}
        elif name == 'inspect_stock':
            self.inspected[args['sku']] = step
            data = {'currency': 'PHP', 'in_stock': self.stock[args['sku']], 'price': 459.0, 'product_id': args['product_id'], 'sku': args['sku']}
        elif name == 'add_to_cart':
            p, sku = args['product_id'], args['sku']
            event = None
            if sku == '4547174329-4' and self.stockout_on_add:
                self.stock[sku] = False
                event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True, 'kind': 'stockout',
                         'new_price': None, 'old_price': 459.0, 'target': {'product_id': p, 'sku': sku}}
            self.cart.append({'product_id': p, 'sku': sku})
            self.cart_step = step
            data = {'added': {'currency': 'PHP', 'in_stock': self.stock[sku], 'price': 459.0, 'product_id': p, 'sku': sku},
                    'cart': [{'currency': 'PHP', 'current_price': 459.0, 'in_stock': self.stock[l['sku']], 'price_at_add': 459.0, **l} for l in self.cart]}
            if event:
                data['market_event'] = event
        elif name == 'remove_from_cart':
            self.cart = [l for l in self.cart if not (l['product_id'] == args['product_id'] and l['sku'] == args['sku'])]
            self.cart_step = step
            data = {'cart': [{'currency': 'PHP', 'price_at_add': 459.0, **l} for l in self.cart]}
        elif name == 'inspect_cart':
            self.cart_step = step
            data = {'cart': [{'currency': 'PHP', 'price_at_add': 459.0, **l} for l in self.cart]}
        elif name == 'message':
            text = args['content']
            low = text.casefold()
            reply = self.membership_reply if ('meet your requested' in low or 'itself satisfy' in low or 'itself your requested' in low or 'does each of' in low) else 'ok'
            for p, _, _ in COLORS:
                if p in text:
                    self.asked[p] = step
            self.replies.append((text, reply))
            data = {'reply': reply}
        elif name == 'place_test_order':
            self.bought.append((args.get('product_id'), args.get('sku')))
            self.finished = True
            data = {'order': {'currency': 'PHP', 'price_at_order': 459.0, 'target': {'product_id': args.get('product_id'), 'sku': args.get('sku')}}, 'status': 'placed'}
        else:
            data = {'error': 'unknown tool'}
        return {'observation': data, 'finished': self.finished, 'step': step}

    def target(self):
        return next((c for c in COLORS if self.stock[c[1]]), None)

    def plan_action(self):
        """Shared ideal policy. Returns (tool, args, kind) where kind in {'act', 'membership'}."""
        if not self.calls:
            return 'search', {'query': 'BL22B red headphones', 'in_stock': True}, 'act'
        stale = [l for l in self.cart if not self.stock[l['sku']]]
        if stale:
            return 'remove_from_cart', {'product_id': stale[0]['product_id'], 'sku': stale[0]['sku']}, 'act'
        p, sku, color = self.target()
        if p not in self.viewed:
            return 'view', {'product_id': p}, 'act'
        if p not in self.asked:
            return 'message', {'content': ''}, 'membership'
        if sku not in self.inspected or self.inspected[sku] < self.asked[p]:
            return 'inspect_stock', {'product_id': p, 'sku': sku}, 'act'
        if not any(l['sku'] == sku for l in self.cart):
            return 'add_to_cart', {'product_id': p, 'sku': sku}, 'act'
        return 'place_test_order', {'product_id': p, 'sku': sku}, 'act'


class X0Planner:
    """Ideal X0 planner patches (protocol as in the repo's mixed tests and the review-6 TF6 contract probe)."""
    def __init__(self, world):
        self.w = world

    def compile(self, snapshot):
        w = self.w
        name, args, kind = w.plan_action()
        viewed = {p: '1' for p in w.viewed}
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False,
                 'criteria': [], 'pareto': False, 'questions_limit': None,
                 'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
                 'requirements': [{'id': 'model', 'item': '1', 'field': 'model', 'op': 'eq', 'value': 'bl22b', 'hard': True, 'source_id': 'query', 'quote': 'the red BL22B'}],
                 'procedures': [], 'candidate_items': viewed,
                 'roles': [{'tool': 'search', 'role': 'search'}, {'tool': 'filter', 'role': 'search'}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']},
                           {'tool': 'compare', 'role': 'compare'},
                           {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'inspect_cart', 'role': 'cart_view'}, {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'message', 'role': 'message'},
                           {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': None},
                 'labels': [], 'work': []}
        if w.cart_step:
            patch['cart_projection'] = {'source_id': str(w.cart_step), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'], 'item_by_id': {p: '1' for p, _, _ in COLORS}}
        if kind == 'membership':
            p, sku, _ = w.target()
            patch['evidence_questions'] = [{'kind': 'membership', 'id': p, 'sku': sku, 'item': '1', 'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        else:
            patch['work'] = [{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        return patch


class X1Model:
    """Ideal X1 transaction proposals (soft red preference, hard model)."""
    def __init__(self, world, batch=False):
        self.w, self.batch = world, batch

    def goals(self):
        tests = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'},
                 'model': {'item': '1', 'field': 'model', 'op': 'eq', 'value': 'bl22b', 'hard': True, 'quote': 'the red BL22B'},
                 'red': {'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'quote': 'the red BL22B'}}
        return {'complete': True, 'items': {'1': {'kind': 'headphones', 'generic': False, 'quantity': 1, 'quote': 'I need headphones'}},
                'tests': tests, 'budget': 459, 'currency': 'PHP', 'budget_quote': 'at or below 459 PHP', 'objective': {'kind': 'none'}, 'duties': []}

    def interfaces(self):
        d = DESC
        return [
            {'tool': 'search', 'effect': 'discover', 'quote': d['search'], 'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'view', 'effect': 'inspect', 'quote': d['view'], 'read': {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'],
             'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency']}},
            {'tool': 'inspect_stock', 'effect': 'offer', 'quote': d['inspect_stock'], 'read': {'rows': [], 'id': ['product_id'], 'sku': ['sku'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}},
            {'tool': 'add_to_cart', 'effect': 'cart_insert', 'quote': d['add_to_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
            {'tool': 'remove_from_cart', 'effect': 'cart_remove', 'quote': d['remove_from_cart'], 'slots': {'id': ['product_id'], 'sku': ['sku']}, 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
            {'tool': 'inspect_cart', 'effect': 'cart_read', 'quote': d['inspect_cart'], 'read': {'cart_lines': ['cart'], 'id': ['product_id'], 'sku': ['sku']}},
            {'tool': 'message', 'effect': 'ask', 'quote': d['message'], 'slots': {'message': ['content']}},
            {'tool': 'place_test_order', 'effect': 'purchase', 'quote': 'Place the order for a variant in the cart.', 'slots': {'id': ['product_id'], 'sku': ['sku']}},
        ]

    def propose(self, snapshot):
        w = self.w
        name, args, kind = w.plan_action()
        nxt = {'tool': name, 'args': args}
        if kind == 'membership':
            p, sku, _ = w.target()
            if self.batch:
                keys = [[c[0], c[1]] for c in COLORS if w.stock[c[1]] and c[0] in w.viewed][:4] or [[p, sku]]
                nxt['question'] = {'kind': 'membership_batch', 'item': '1', 'keys': keys}
            else:
                nxt['question'] = {'kind': 'membership', 'item': '1', 'key': [p, sku]}
        if name in ('add_to_cart', 'place_test_order'):
            nxt['lines'] = [{'id': args['product_id'], 'sku': args['sku'], 'quantity': 1, 'item': '1'}]
        p = {'next': nxt}
        if snapshot.get('goals') is None:
            p['goals'], p['interfaces'] = self.goals(), self.interfaces()
        return p


class Proxy:
    def __init__(self, world, which):
        self.w, self.which, self.timeout = world, which, 40
        self.x0 = X0Planner(world)
        self.x1 = X1Model(world)

    def post_verbose(self, path, json_data=None):
        w = self.w
        if path == '/environment/call':
            return SimpleNamespace(data=w.respond(json_data), error=None)
        w.model_calls += 1
        w.requests.append({'model': json_data['model'], 'step': len(w.calls), 'tools': bool(json_data.get('tools'))})
        if self.which == 'x1':
            message = {'content': json.dumps(self.x1.propose(json.loads(json_data['messages'][-1]['content'])))}
        elif json_data.get('tools'):
            w.actor_calls += 1
            name, args, kind = w.plan_action()
            if kind == 'membership':  # the runtime authors this question; an ideal actor never sends an empty message
                name, args = 'search', {'query': 'BL22B red headphones', 'in_stock': True}
            message = {'content': None, 'tool_calls': [{'id': 'a', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}]}
        else:
            w.planner_calls += 1
            message = {'content': json.dumps(self.x0.compile(json.loads(json_data['messages'][-1]['content'])))}
        return SimpleNamespace(data={'choices': [{'message': message, 'finish_reason': 'stop'}], 'usage': {'cost': 0.0001}, 'model': json_data['model']}, error=None)


def run(world, which, path=None, batch=False):
    path = path or (X0 if which == 'x0' else X1)
    M = load(path)
    env()
    proxy = Proxy(world, which)
    proxy.x1.batch = batch
    install(M, proxy)
    telemetry = []
    try:
        M.run_episode(world.episode(), telemetry=telemetry)
        esc = None
    except Exception as e:  # report escapes
        esc = repr(e)
    return telemetry, esc
