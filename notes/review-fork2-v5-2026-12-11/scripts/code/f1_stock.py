import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])

class StockoutStore(MsgStore):
    """Adding p-c succeeds but the item goes out of stock on addition and stays in the cart (TF6-like)."""
    def __init__(self, listings, shape):
        super().__init__(listings)
        self.shape = shape
    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        if name == 'cart_set' and args.get('item_id') == 'p-c' and int(args.get('quantity', 1)) > 0:
            self.log.append((name, dict(args)))
            self.step += 1
            self.calls.append(name)
            self.cart['p-c'] = int(args.get('quantity', 1))
            self.listings['p-c']['in_stock'] = False
            st = self.cart_state()
            for l in st['lines']:
                l['in_stock'] = l['item_id'] != 'p-c'
            if self.shape == 'event':
                st['events'] = [{'type': 'stockout', 'item_id': 'p-c', 'message': 'p-c went out of stock while being added; it remains in the cart'}]
            elif self.shape == 'refuse_msg':
                st = {'success': False, 'message': 'Item p-c is out of stock and could not be added.'}
                self.cart.pop('p-c')
            return {'observation': st, 'finished': False, 'step': self.step}
        if name == 'checkout':
            self.log.append((name, dict(args)))
            if any(not self.listings[i].get('in_stock', True) for i, q in self.cart.items() if q > 0):
                self.step += 1
                self.ended = ('bought_with_stockout', dict(self.cart))
                return {'observation': {'status': 'ordered'}, 'finished': True, 'step': self.step}
        return super().respond(body)

cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
         L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
basket = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
for shape in ('event', 'refuse_msg'):
    ep, _ = LIB['episode'](m, client, cards, basket, budget=5000, pick='cheapest', steps=10)
    shop = StockoutStore({l['item_id']: dict(l) for l in cards}, shape)
    client.handler = shop.respond
    ep.set_cart({'p-h': 1}, 0)
    r = ep.order_proven('case')
    print(shape, '| order_proven ->', r, '| ended', shop.ended, '| calls', [a[0] for a in shop.log], '| sold_out(p-c)', ep.sold_out('p-c'), '| unavailable', ep.unavailable)
    print('   trace', [e.get('kind') for e in ep.trace if isinstance(e, dict) and e.get('kind', '').startswith(('proven', 'cart_refused'))])
