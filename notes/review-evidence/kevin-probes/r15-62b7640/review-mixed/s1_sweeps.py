"""X1 step-limit sweeps 1-30 for the fresh price/event findings. Usage: s1_sweeps.py v16|v15"""
import sys, copy
from common1 import *
V = sys.argv[1]
class CW1(RW1):
    def __init__(self, n, true_price=470, ev_price=430, added_old=False, event=True):
        super().__init__('normal', max_steps=n); self.tp, self.ep, self.added_old, self.event = true_price, ev_price, added_old, event
    def handle(self, name, args):
        fire = name == 'add_to_cart' and args.get('sku') == 'h1-r' and not getattr(self, 'done', False)
        if fire: self.done = True; self.variant('h1', 'h1-r')[1]['price'] = float(self.tp)
        out = super().handle(name, args)
        if fire:
            out = copy.deepcopy(out); out['added']['price'] = 459.0 if self.added_old else float(self.tp)
            for l in out['cart']:
                if l['sku'] == 'h1-r': l['current_price'] = float(self.tp)
            if self.event:
                out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True, 'kind': 'price_change', 'new_price': float(self.ep), 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
        return out
def off(pid, sku):
    def f(w): w.variant(pid, sku)[1]['in_stock'] = False
    return f
EV = {'contract_version': 'oro_event_v3', 'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'new_price': None, 'currency': 'PHP', 'target': {'sku': 'h1-r'}}
rows = [
    ('CONFLICT rows470+event430, natural', lambda n: CW1(n), None),
    ('CONFLICT rows470+event430, insist-red', lambda n: CW1(n), force_red),
    ('R2 added-old459/cart-new470 no event, natural', lambda n: CW1(n, added_old=True, event=False), None),
    ('V3 sku-only stockout target, red truly OUT', lambda n: RW1('normal', max_steps=n, extra_events=[('add_to_cart', 'h1-r', EV, off('h1', 'h1-r'))]), None),
]
for label, mk, force in rows:
    res = []
    for n in range(1, 31):
        w, wf = go(mk(n), V, force=force)
        res.append((n, w.outcome, len(w.calls)))
    wrong = [n for n, o, s in res if '@470' in o or '[OOS]' in o]
    print('[%s] %-46s %s wrong_limits=%s' % (V, label, fmt(res), wrong))
