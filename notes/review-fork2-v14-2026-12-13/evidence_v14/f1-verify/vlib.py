"""Independent harness for verifying the F1 findings. Loads v13 and v14 from the repo (read-only) through
forks/fork_2/checks/finish.py's load(); builds episodes with the replica record shape (id, name, aisle_name, price,
stock_ok, facts) rather than the reviewer's attributes shape. No model (no_credit), no network.
"""
import sys
sys.dont_write_bytecode = True
import json
import runpy
from pathlib import Path

REPO = Path('/work/_tensor/oro/private/oro')
LIB = runpy.run_path(str(REPO / 'forks/fork_2/checks/finish.py'), run_name='lib')
PATHS = {'v13': str(REPO / 'forks/fork_2/agent_v13.py'), 'v14': str(REPO / 'forks/fork_2/agent.py')}
ROWK = ('id', 'name', 'aisle_name', 'price', 'stock_ok')
CHECKOUT = {'id': 'k0', 'type': 'function', 'function': {'name': 'checkout', 'arguments': '{}'}}
TOOLS = [
    ('search_items', {'query': {'type': 'string'}}, ['query']),
    ('open_item', {'item_id': {'type': 'string'}}, ['item_id']),
    ('cart_set', {'item_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 0}}, ['item_id', 'quantity']),
    ('cart_show', {}, []),
    ('checkout', {}, []),
    ('end_without_buying', {'reason': {'type': 'string'}}, ['reason']),
    ('message_customer', {'text': {'type': 'string'}}, ['text']),
]


def load_all():
    return {v: LIB['load'](p) for v, p in PATHS.items()}


def rec(ident, name, aisle, price, facts, **top):
    r = {'id': ident, 'name': name, 'aisle_name': aisle, 'price': price, 'stock_ok': True}
    if facts is not None:
        r['facts'] = facts
    r.update(top)
    return r


class Shop:
    def __init__(self, records):
        self.records = records
        self.cart, self.step, self.ended, self.log = {}, 0, None, []

    def respond(self, body):
        a = body.get('action') or {}
        name, args = a.get('name'), a.get('args') or {}
        self.step += 1
        self.log.append((name, json.dumps(args, sort_keys=True)))
        done = False
        if name == 'search_items':
            q = set(str(args.get('query') or '').lower().split())
            def words(r):
                return (str(r.get('name')) + ' ' + ' '.join(str(v) for v in (r.get('facts') or {}).values())).lower().replace(':', ' ').split()
            seen = {'results': [{k: r.get(k) for k in ROWK} for r in self.records.values() if q & set(words(r))][:10]}
        elif name == 'open_item':
            r = self.records.get(args.get('item_id'))
            seen = dict(r) if r else {'error': 'no such item'}
        elif name == 'cart_set':
            if args.get('item_id') not in self.records:
                seen = {'error': 'no such item'}
            else:
                self.cart[args['item_id']] = int(args.get('quantity', 1))
                seen = self.state()
        elif name == 'cart_show':
            seen = self.state()
        elif name == 'checkout':
            seen, done, self.ended = {'status': 'ordered', 'order': self.state()}, True, ('bought', dict(self.cart))
        elif name == 'end_without_buying':
            seen, done, self.ended = {'status': 'ended'}, True, ('declined', {})
        else:
            seen = {'results': []}
        return {'observation': seen, 'finished': done, 'step': self.step}

    def state(self):
        lines = [{'item_id': i, 'quantity': n, 'price': self.records[i]['price']} for i, n in self.cart.items() if n > 0]
        return {'lines': lines, 'total': sum(l['price'] * l['quantity'] for l in lines)}


def make(m, client, records, items, cart, seen=None, budget=500, pick='any', steps=40, told=None, stepped=6):
    shop = Shop(records)
    client.handler = shop.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in TOOLS]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': steps}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'x'}, 'pick': pick, 'budget_scope': 'total',
                'process': [], 'search_words': {'tool': 'search_items', 'field': 'query', 'args': {}}}
    ep.budget = budget
    ep.items = [m.Item(n, s, q, list(mu)) for n, s, q, mu in items]
    for k, needs in (told or {}).items():
        ep.items[k - 1].told = list(needs)
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    seen = list(records) if seen is None else list(seen)
    ep.absorb({'results': [{k: records[i].get(k) for k in ROWK} for i in seen]})
    for i in seen:
        ep.absorb(dict(records[i]))
    ep.set_cart(dict(cart), 0)
    ep.env.step = stepped
    shop.log.clear()
    return ep, shop


def checkout(ep, shop, tries=4):
    replies = []
    for t in range(tries):
        if shop.ended:
            break
        try:
            replies.append(str(ep.call_reply([CHECKOUT], 0, dict(CHECKOUT, id=f'k{t}'), {})))
        except Exception as exc:
            replies.append(f'EXC {type(exc).__name__}: {exc}')
            break
    ev = [(e['kind'], e.get('need'), e.get('best'), e.get('moved')) for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('silent_search', 'pick_swap', 'swap_refused')]
    return {'ended': shop.ended[0] if shop.ended else 'not ended', 'bought': sorted(i for i, n in (shop.ended[1] if shop.ended else {}).items() if n > 0),
            'searches': [a for n, a in shop.log if n == 'search_items'], 'events': ev, 'replies': [r[:160].replace('\n', ' | ') for r in replies]}
