"""S6: a market_event that changes PRICE on cart insertion (same oro_event_v3 envelope as the recorded stockout) is
ignored; with no approval duty the runtime permits purchase on the stale pre-insertion price, over the budget."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M

class PriceWorld(RealTF6World):
    def handle(self, name, args):
        if name == 'add_to_cart' and args.get('sku') == 'h1-r' and self.variant('h1', 'h1-r')[1]['price'] == 459.0:
            v = self.variant('h1', 'h1-r')[1]; v['price'] = 499.0
            out = super().handle(name, args)
            out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                                   'kind': 'price_change', 'new_price': 499.0, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
            return out
        return super().handle(name, args)

m = load(); w = PriceWorld('normal')
h, ev, px = run(m, w, M.IdealModel(w, 'plain'))
wf = m._captured[-1]
print('calls :', [c['name'] for c in w.calls])
print('add_to_cart observation:', h[-2]['environment_result']['observation'] if len(h) > 1 else None)
print('orders:', w.orders, ' price actually charged:', w.variant('h1', 'h1-r')[1]['price'], ' budget: 459 PHP (at or below)')
print('workflow listing price for h1-r:', wf.listings[('h1', 'h1-r')]['price'])
