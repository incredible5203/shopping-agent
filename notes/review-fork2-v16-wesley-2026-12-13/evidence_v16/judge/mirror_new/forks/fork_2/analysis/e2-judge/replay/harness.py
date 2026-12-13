"""Copied (read-only) from forks/fork_2/checks/finish.py: offline episode builder, no model, no network."""
import importlib.util, json, sys, types
TOOLS = [
    ('search_items', {'query': {'type': 'string'}}, ['query']),
    ('open_item', {'item_id': {'type': 'string'}}, ['item_id']),
    ('cart_set', {'item_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 0}}, ['item_id', 'quantity']),
    ('cart_show', {}, []),
    ('checkout', {}, []),
    ('end_without_buying', {'reason': {'type': 'string'}}, ['reason']),
    ('message_customer', {'text': {'type': 'string'}}, ['text']),
]
ROLES = {'search': 'search_items', 'open': 'open_item', 'offer': None, 'compare': None, 'cart': 'cart_set',
         'cart_view': 'cart_show', 'buy': 'checkout', 'refuse': 'end_without_buying', 'ask': 'message_customer'}


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


class Store:
    def __init__(self, listings, refuse_first=False, limit=None):
        self.listings = listings
        self.cart = {}
        self.step = 0
        self.refusals = 1 if refuse_first else 0
        self.limit = limit
        self.ended = None
        self.calls = []

    def cart_state(self):
        lines = [{'item_id': i, 'quantity': n, 'price': self.listings[i]['price']} for i, n in self.cart.items() if n > 0]
        return {'lines': lines, 'total': sum(l['price'] * l['quantity'] for l in lines)}

    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.step += 1
        self.calls.append(name)
        done = False
        if name == 'cart_set':
            self.cart[args['item_id']] = int(args.get('quantity', 1))
            seen = self.cart_state()
        elif name == 'cart_show':
            seen = self.cart_state()
        elif name == 'open_item':
            seen = self.listings.get(args.get('item_id'), {'error': 'no such item'})
        elif name == 'checkout':
            if self.refusals and (self.limit is None or self.cart_state()['total'] > self.limit):
                self.refusals -= 1
                seen = {'status': 'refused', 'reason': 'The order total is over what I can spend.'}
            else:
                seen, done, self.ended = {'status': 'ordered', 'order': self.cart_state()}, True, ('bought', dict(self.cart))
        elif name == 'end_without_buying':
            seen, done, self.ended = {'status': 'ended'}, True, ('declined', {})
        else:
            seen = {'results': []}
        return {'observation': seen, 'finished': done, 'step': self.step}


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        handler = None

        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            if route == '/environment/call' and ProxyClient.handler:
                return Reply(ProxyClient.handler(body))
            return Reply(None, {'status': 503, 'body': 'no model in offline cases'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('finish_case_agent', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.time.sleep = lambda seconds: None
    return module, ProxyClient


def listing(ident, category, price, facts, stock=True):
    return {'item_id': ident, 'title': f'{category} listing {ident} with a long descriptive title for the store page',
            'category': category, 'price': price, 'in_stock': stock, 'attributes': facts}


def episode(m, client, listings, items, budget=None, scope='total', pick='any', steps=40, refuse_first=False, cart=()):
    store = Store({l['item_id']: l for l in listings}, refuse_first, budget if scope == 'total' else None)
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in TOOLS]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': steps}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(ROLES)
    ep.brief = {'roles': dict(ROLES), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing in the store fits the request.'},
                'pick': pick, 'budget_scope': scope if budget is not None else None, 'process': []}
    ep.budget = budget
    ep.items = [m.Item(name, shelf, qty, list(musts)) for name, shelf, qty, musts in items]
    ep.price_key, ep.stock_key = 'price', 'in_stock'
    ep.absorb({'results': [{k: v for k, v in l.items() if k != 'attributes'} for l in listings]})
    for l in listings:
        ep.absorb(l)
    if cart:
        ep.set_cart(dict(cart), 0)
    return ep, store


