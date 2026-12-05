"""S6b: stockout on insertion visible only in added.in_stock/cart[].in_stock (no market_event) -> purchase proceeds."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
class NoEventWorld(RealTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart': out.pop('market_event', None)
        return out
m = load(); w = NoEventWorld('stockout')
h, ev, px = run(m, w, M.IdealModel(w, 'plain'))
print('calls :', [c['name'] + '(' + c['args'].get('sku', '') + ')' for c in w.calls])
print('orders:', w.orders, ' h1-r in_stock at order time:', w.variant('h1', 'h1-r')[1]['in_stock'])
