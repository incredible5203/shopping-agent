"""X0 step-limit sweeps 1-30 for the fresh price/event findings. Usage: s0_sweeps.py v18|v17"""
import sys, copy
from common0 import *
from pw0 import PW
from ew0 import EW, ev, DROP
V = sys.argv[1]
def reread_after_change(w):
    if w.fired and not any(c['name'] == 'inspect_stock' for c in w.calls[w.fired:]):
        return ('inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'})
    return remove_over(w)
class CW(RW):
    """rows 470 (true) + event 430 on red add"""
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == 'h1-r' and not getattr(self, 'done', False):
            self.done = True; self.variant('h1', 'h1-r')[1]['price'] = 470
            out = copy.deepcopy(out); out['added']['price'] = 470.0
            for l in out['cart']:
                if l['sku'] == 'h1-r': l['current_price'] = 470.0
            out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True, 'kind': 'price_change', 'new_price': 430.0, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
        return out
rows = [
    ('R1 rise cart-only, insist-red', lambda: PW(added='absent', cart='new'), dict(select=keep_red)),
    ('R2 rise added-old/cart-new, insist-red', lambda: PW(added='old', cart='new'), dict(select=keep_red)),
    ('R4 rise event-only, insist-red', lambda: PW(added='old', cart='old', event='price_change'), dict(select=keep_red)),
    ('D3 drop event-only, natural', lambda: PW(new=430, added='old', cart='old', event='price_change'), {}),
    ('D3 drop event-only, reread planner', lambda: PW(new=430, added='old', cart='old', event='price_change'), dict(pre_action=reread_after_change)),
    ('CONFLICT rows470+event430, insist-red', CW, dict(select=keep_red)),
    ('V1 targetless stockout on view(h1), natural', lambda: EW(act='view', sku=None, pid='h1', event=ev(target=DROP)), {}),
]
for label, mk, kw in rows:
    res = sweep0(mk, V, **kw)
    wrong = [n for n, o, s in res if '@470' in o]
    print('[%s] %-46s %s wrong@470_limits=%s' % (V, label, fmt(res), wrong))
