from hx0 import *
import hx0
caps = []
orig_load = hx0.load
def load2(v='new'):
    m = orig_load(v)
    oi = m.LivePlan.__init__
    def init(self, *a, **k):
        oi(self, *a, **k); caps.append(self)
    m.LivePlan.__init__ = init
    return m
hx0.load = load2
class Unrel(RecordedTF6World):
    def handle(self, name, args):
        if name == 'place_test_order':
            self.orders.append({'sku': args.get('sku')}); self.finished = True
            return {'status': 'placed'}
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == 'h1-r':
            self.variant('h3', 'h3-r')[1]['in_stock'] = False
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h3', 'sku': 'h3-r'}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 399, 'new_price': None, 'currency': 'PHP'}
        return out
# natural planner: always picks by world truth (red in stock) -> what does X0 do?
run(Unrel('normal'), 'new', label='N3n natural planner (truth: red in stock) after unrelated QX9 event')
s = caps[-1]
print('   X0 believes stock:', {k: s.engine._field(k, '@stock')[0] for k in [('h1','h1-r'),('h2','h2-b'),('h3','h3-r')]}, 'stockout_evidence:', s.stockout_evidence)
