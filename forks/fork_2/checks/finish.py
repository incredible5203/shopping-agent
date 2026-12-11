"""Offline cases for how a Sasu-line agent ends an episode: fills, the decline call, the last checkout.

Each case builds the agent's real episode object over a small in-process store, sets the brief, the items and the
listings the agent has read, and calls the agent's own ending code (`finish`, `sound_end`, the fill paths). No model is
called (the episode runs as if model credit were gone) and no network is used. Each case states the ending that a
correct agent reaches; a case passes when the agent reaches it.

Usage: python3 -I checks/finish.py AGENT_PATH
"""
import importlib.util
import json
import sys
import types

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


CARDS = [listing('p-c00001', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}),
         listing('p-c00002', 'Cardigans', 1100, {'color': 'brown', 'material': 'wool'})]
HOODS_UNSTATED = [listing('p-h00001', 'Hoodies', 900, {'material': 'cotton', 'fit': 'regular'})]
HOODS_RED = [listing('p-h00002', 'Hoodies', 900, {'color': 'red', 'material': 'cotton'})]
HOODS_MOSTLY_STATED = [listing('p-h00003', 'Hoodies', 700, {'material': 'cotton', 'fit': 'loose'}),
                       listing('p-h00004', 'Hoodies', 950, {'color': 'red', 'material': 'cotton'}),
                       listing('p-h00005', 'Hoodies', 990, {'color': 'grey', 'material': 'fleece'})]
TWO = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]


def cases():
    return [
        ('basket: one item has only a listing that does not state the property (few listings state it)', 'bought',
         dict(listings=CARDS + HOODS_UNSTATED, items=TWO, budget=3000, cart=[('p-c00001', 1)]), 'finish'),
        ('basket: the second item\'s only listing states another value', 'declined',
         dict(listings=CARDS + HOODS_RED, items=TWO, budget=3000, cart=[('p-c00001', 1)]), 'finish'),
        ('basket: the silent listing is on a shelf where other listings state the property, and those contradict', 'declined',
         dict(listings=CARDS + HOODS_MOSTLY_STATED, items=TWO, budget=3000, cart=[('p-c00001', 1)]), 'finish'),
        ('empty cart: no read listing states the property, and the affordable listing is bought', 'bought',
         dict(listings=[listing('p-c00011', 'Cardigans', 2600, {'color': 'blue', 'material': 'wool'}), listing('p-c00012', 'Cardigans', 1800, {'color': 'blue', 'fit': 'regular'})],
              items=[('cardigan', 'Cardigans', 1, ['color: blue', 'fabric: cotton'])], budget=2000), 'finish'),
        ('empty cart: one of three read listings states colour, so the silent ones are ruled out', 'declined',
         dict(listings=[listing('p-c00003', 'Cardigans', 2600, {'color': 'blue', 'material': 'wool'}), listing('p-c00004', 'Cardigans', 1800, {'material': 'wool', 'fit': 'regular'}),
                        listing('p-c00010', 'Cardigans', 2200, {'material': 'acrylic', 'fit': 'loose'})],
              items=[('cardigan', 'Cardigans', 1, ['color: blue'])], budget=2000), 'finish'),
        ('empty cart: every listing is over budget', 'declined',
         dict(listings=[listing('p-c00003', 'Cardigans', 2600, {'color': 'blue', 'material': 'wool'}), listing('p-c00005', 'Cardigans', 2500, {'material': 'wool', 'fit': 'regular'})],
              items=[('cardigan', 'Cardigans', 1, ['color: blue'])], budget=2000), 'finish'),
        ('exclusion: the only listing states the excluded value', 'declined',
         dict(listings=[listing('p-c00006', 'Cardigans', 1000, {'color': 'red', 'material': 'wool'})], items=[('cardigan', 'Cardigans', 1, ['color: not red'])], budget=2000), 'finish'),
        ('exclusion: the listing states another value', 'bought',
         dict(listings=[listing('p-c00007', 'Cardigans', 1000, {'color': 'green', 'material': 'wool'})], items=[('cardigan', 'Cardigans', 1, ['color: not red'])], budget=2000), 'finish'),
        ('decline call with a cart line per item that no record contradicts', 'bought',
         dict(listings=CARDS + HOODS_UNSTATED, items=TWO, budget=3000, cart=[('p-c00001', 1), ('p-h00001', 1)]), 'sound_end'),
        ('decline call with a cart line that states another value', 'not bought',
         dict(listings=CARDS + HOODS_RED, items=TWO, budget=3000, cart=[('p-c00001', 1), ('p-h00002', 1)]), 'sound_end'),
        ('last checkout refused over budget: a cheaper fitting basket exists', 'bought',
         dict(listings=CARDS + HOODS_UNSTATED + [listing('p-c00009', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})], items=TWO, budget=2000,
              cart=[('p-c00001', 1), ('p-h00001', 1)], refuse_first=True), 'finish_last'),
        ('last checkout refused over budget: the only cheaper cardigan is silent where its shelf states colour', 'declined',
         dict(listings=CARDS + HOODS_UNSTATED + [listing('p-c00008', 'Cardigans', 1000, {'material': 'wool', 'fit': 'regular'})], items=TWO, budget=2000,
              cart=[('p-c00001', 1), ('p-h00001', 1)], refuse_first=True), 'finish_last'),
        ('basket: two cart lines for the first item and none for the second', 'bought',
         dict(listings=CARDS + HOODS_UNSTATED, items=TWO, budget=4000, cart=[('p-c00001', 1), ('p-c00002', 1)]), 'finish_basket'),
    ]


def main():
    m, client = load(sys.argv[1])
    results = []
    for name, want, setup, act in cases():
        ep, store = episode(m, client, **setup)
        try:
            if act == 'finish':
                ep.finish(again=True)
                if not ep.finished:
                    ep.finish()
            elif act == 'finish_last':
                ep.finish()
            elif act == 'finish_basket':
                ep.finish(again=True)
                if store.ended and store.ended[0] == 'bought' and sorted(i for i, n in store.ended[1].items() if n > 0) != ['p-c00001', 'p-h00001']:
                    store.ended = ('bought the wrong lines', store.ended[1])
            else:
                ep.sound_end() if hasattr(ep, 'sound_end') else None
            error = None
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'[:200]
        ended = store.ended[0] if store.ended else 'not ended'
        got = ended if want != 'not bought' else ('bought' if ended == 'bought' else 'not bought')
        results.append({'case': name, 'want': want, 'got': got, 'ok': got == want and error is None, 'cart': store.ended[1] if store.ended else store.cart, 'error': error})
    for r in results:
        print(('ok ' if r['ok'] else 'BAD'), r['case'], '| want', r['want'], '| got', r['got'], '|', json.dumps(r['cart']), r['error'] or '')
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
