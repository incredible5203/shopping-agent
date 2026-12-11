import json, runpy, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]
LIB = runpy.run_path(str(REPO / 'forks/fork_2/checks/finish.py'), run_name='lib')
L = LIB['listing']
APPROVAL = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False}]
REFUSE = {'reason': 'Nothing in the store fits the request.'}

class MsgStore(LIB['Store']):
    def __init__(self, listings, replies=('Yes, go ahead.',), add_fail=(), stock_after=None):
        super().__init__(listings)
        self.replies, self.add_fail, self.log = list(replies), set(add_fail), []
        self.nmsg = 0
    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.log.append((name, dict(args)))
        if name == 'message_customer':
            self.step += 1
            r = self.replies[min(self.nmsg, len(self.replies)-1)]
            self.nmsg += 1
            return {'observation': {'reply': r}, 'finished': False, 'step': self.step}
        if name == 'cart_set' and args.get('item_id') in self.add_fail and int(args.get('quantity', 1)) > 0:
            self.step += 1
            return {'observation': {'error': 'Out of stock: this item cannot be added to the cart.'}, 'finished': False, 'step': self.step}
        return super().respond(body)

def episode(m, client, listings, items, budget=None, scope='total', pick='any', steps=40, cart=(), process=(), replies=('Yes, go ahead.',), add_fail=()):
    ep, store = LIB['episode'](m, client, listings, items, budget=budget, scope=scope, pick=pick, steps=steps)
    shop = MsgStore(store.listings, replies, add_fail)
    client.handler = shop.respond
    ep.process = [dict(p) for p in process]
    ep.brief['process'] = list(process)
    if cart:
        ep.set_cart(dict(cart), 0)
    return ep, shop

def call(ep, tool, args, cid='c1'):
    c = {'id': cid, 'function': {'name': tool, 'arguments': json.dumps(args)}}
    return ep.call_reply([c], 0, c, {})

def bought(shop):
    return {i: q for i, q in shop.ended[1].items() if q > 0} if shop.ended and shop.ended[0] == 'bought' else None

def kinds(ep, *ks):
    return [e for e in ep.trace if isinstance(e, dict) and e.get('kind') in ks]

def load(path):
    return LIB['load'](path)
