import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])

class TF6Store(MsgStore):
    """Reply shape of the TF6 fixture: the add succeeds, the item flips to out of stock, a stockout market_event."""
    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        if name == 'cart_set' and args.get('item_id') == 'p-c' and int(args.get('quantity', 1)) > 0:
            self.log.append((name, dict(args))); self.step += 1
            self.cart['p-c'] = int(args.get('quantity', 1))
            self.listings['p-c']['in_stock'] = False
            cart = [{'item_id': i, 'quantity': q, 'price': self.listings[i]['price'], 'in_stock': self.listings[i].get('in_stock', True)} for i, q in self.cart.items() if q > 0]
            obs = {'added': {'item_id': 'p-c', 'in_stock': False, 'price': 1000}, 'cart': cart,
                   'market_event': {'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'target': {'item_id': 'p-c'}}}
            return {'observation': obs, 'finished': False, 'step': self.step}
        if name == 'checkout':
            self.log.append((name, dict(args))); self.step += 1
            if any(not self.listings[i].get('in_stock', True) for i, q in self.cart.items() if q > 0):
                return {'observation': {'error': 'An item in the cart is out of stock.'}, 'finished': False, 'step': self.step}
            self.ended = ('bought', dict(self.cart))
            return {'observation': {'status': 'ordered'}, 'finished': True, 'step': self.step}
        return super().respond(body)

cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
         L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
basket = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]

# D2: order_proven
ep, _ = LIB['episode'](m, client, cards, basket, budget=5000, pick='cheapest', steps=10)
shop = TF6Store({l['item_id']: dict(l) for l in cards}); client.handler = shop.respond
ep.set_cart({'p-h': 1}, 0)
r = ep.order_proven('case')
print('D2 order_proven ->', r, '| finished', ep.finished, '| calls', [a[0] for a in shop.log], '| sold_out(p-c)', ep.sold_out('p-c'))
print('   trace', [e.get('kind') for e in ep.trace if isinstance(e, dict) and str(e.get('kind', '')).startswith('proven')])

# D1: pick_swap from p-a (1500) to cheaper p-c (1000) that stocks out on add
ep, _ = LIB['episode'](m, client, cards, basket, budget=5000, pick='cheapest', steps=20)
shop = TF6Store({l['item_id']: dict(l) for l in cards}); client.handler = shop.respond
ep.set_cart({'p-a': 1, 'p-h': 1}, 0)
out = ep.pick_swap()
print('D1 pick_swap ->', out[:160])
print('   store cart', {i: q for i, q in shop.cart.items() if q > 0}, '| sold_out(p-c)', ep.sold_out('p-c'), '| agent cart_ids', ep.cart_ids())
