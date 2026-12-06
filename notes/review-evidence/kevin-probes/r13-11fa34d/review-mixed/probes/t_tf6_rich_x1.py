"""X0 and X1 on the recorded-like 10-row TF6 catalogue, recorded stockout at the red add, honest trigger."""
import sys, copy
from tf6rich import products, RED, GOLD, COL
import hx1
from hx1 import RealTF6World, TModel, trigger_goals, summary, run as run1

class W1(RealTF6World):
    def __init__(self, mode='stockout', **kw):
        super().__init__(mode, **kw); self.products = products()
    def handle(self, name, args):
        if name == 'add_to_cart' and self.mode == 'stockout' and args.get('sku') == RED[1]:
            v = self.variant(*RED)[1]
            if v['in_stock']:
                p = self.variant(*RED)[0]
                v['in_stock'] = False
                self.cart.append({'product_id': RED[0], 'sku': RED[1], 'price_at_add': v['price']})
                out = {'added': {'currency': 'PHP', 'in_stock': False, 'price': v['price'], 'product_id': RED[0], 'sku': RED[1]},
                       'cart': [{'currency': 'PHP', 'current_price': self.variant(l['product_id'], l['sku'])[1]['price'], 'in_stock': self.variant(l['product_id'], l['sku'])[1]['in_stock'],
                                 'price_at_add': l['price_at_add'], 'product_id': l['product_id'], 'sku': l['sku']} for l in self.cart],
                       'market_event': {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True, 'kind': 'stockout', 'new_price': None, 'old_price': 459.0, 'target': {'product_id': RED[0], 'sku': RED[1]}}}
                return out
        return super().handle(name, args)

def x1_goals(q, trig=True):
    g = trigger_goals(q, trigger=trig)
    return g
class M1(TModel):
    def __init__(self, w, gf, only_bl=False, **kw):
        super().__init__(w, gf, **kw); self.only_bl = only_bl
    def propose(self, snap, request):
        if self.only_bl:
            # hide non-BL22B unopened rows from the view loop (model chooses not to open them)
            snap = copy.deepcopy(snap)
            snap['listings'] = [l for l in snap['listings'] if 'BL22B' in l.get('title', '') or l.get('opened')]
        return super().propose(snap, request)

print('##### X1 (agent_v1.py)')
for only_bl in (False, True):
    for trig in (True, False):
        for v in ('new', 'old') if trig and not only_bl else ('new',):
            m = hx1.load(v); w = W1('stockout')
            run1(m, w, M1(w, lambda q, t=trig: x1_goals(q, t), only_bl=only_bl))
            wf = m._captured[-1]
            o = w.orders[0] if w.orders else None
            print('X1 %-3s rich stockout trigger=%-5s views=%-10s -> order=%s colour=%s steps=%d msgs=%d diag=%s' % (v, trig, 'BL22B-only' if only_bl else 'all', o, COL.get(o), len(w.calls), len(w.messages), [d[:80] for d in wf.diagnostics[-1:]]))
m = hx1.load('new'); w = W1('normal'); run1(m, w, M1(w, lambda q: x1_goals(q, True)))
print('X1 new rich normal trigger=True -> order=%s steps=%d' % (w.orders, len(w.calls)))

