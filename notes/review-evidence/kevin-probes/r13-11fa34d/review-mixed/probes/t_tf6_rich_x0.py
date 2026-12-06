"""X0 on the recorded-like 10-row TF6 catalogue (see tf6rich.py)."""
import sys, copy
from tf6rich import products, RED, GOLD, COL
import hx0
from hx0 import RecordedTF6World
print('##### X0 (agent.py)')
class W0(RecordedTF6World):
    def __init__(self, mode='stockout'):
        super().__init__('normal'); self.mode = mode; self.products = products()
    def handle(self, name, args):
        if name == 'add_to_cart' and self.mode == 'stockout' and args['sku'] == RED[1] and self.variant(*RED)[1]['in_stock']:
            v = self.variant(*RED)[1]; v['in_stock'] = False
            self.cart.append({'product_id': RED[0], 'sku': RED[1], 'price_at_add': v['price']})
            event = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': RED[0], 'sku': RED[1]}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 459.0, 'new_price': None, 'currency': 'PHP'}
            self.events.append(event)
            return {'added': {'product_id': RED[0], **copy.deepcopy(v)}, 'cart': [{**l, 'currency': 'PHP', 'current_price': self.variant(l['product_id'], l['sku'])[1]['price'], 'in_stock': self.variant(l['product_id'], l['sku'])[1]['in_stock']} for l in self.cart], 'market_event': event}
        return super().handle(name, args)

def rich_rules(patch, world):
    for r in patch['requirements']:
        if r['id'] == 'model': r['value'] = 'bl22b'
def tier0(p, v): return 0 if p['facts']['model'] == 'bl22b' and v['options'] == 'red' else 1 if p['facts']['model'] == 'bl22b' else 2
def select_rich(world):
    el = [(p, v) for p in world.products for v in p['variants'] if v['in_stock'] and v['price'] <= 459]
    return min(el, key=lambda pv: (tier0(*pv), pv[0]['product_id']))
for trig in (True, False):
    for v in ('new', 'old') if trig else ('new',):
        w = W0('stockout')
        hx0.run(w, v, trigger=trig, ask_all=False, select=select_rich, patch_hook=rich_rules, label='X0 rich stockout trigger=%s' % trig, verbose=True)
w = W0('normal'); hx0.run(w, 'new', ask_all=False, select=select_rich, patch_hook=rich_rules, label='X0 rich normal trigger=True', verbose=False)
