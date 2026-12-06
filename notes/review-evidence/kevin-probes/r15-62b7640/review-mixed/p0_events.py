"""X0 fresh targetless / other-target event variants (documented kind 'stockout', oro_event_v3 fields), TF6 recorded
shape, honest trigger. Delivery step is asserted per row. Planners: natural (world-truth tiers); refresh (after any
event, inspect_stock the selected/cart SKU once, then natural); force-beige (red first, then beige after the event).
Usage: p0_events.py v18|v17"""
import sys, copy
from common0 import *

EV3 = {'contract_version': 'oro_event_v3', 'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'new_price': None, 'currency': 'PHP'}
def ev(**kw):
    e = dict(EV3); e.update(kw); return {k: v for k, v in e.items() if v is not DROP}
DROP = object()

class EW(RW):
    """(search events are injected in respond so the harness search-stripping keeps them)"""
    def __init__(self, mode='normal', act='add_to_cart', sku='h1-r', pid=None, event=None, effect=None, after_loss=False):
        super().__init__(mode); self.act, self.sku, self.pid, self.event, self.effect, self.after_loss = act, sku, pid, event, effect, after_loss
        self.fired = None
    def handle(self, name, args):
        fire = (self.fired is None and name == self.act and (self.sku is None or args.get('sku') == self.sku)
                and (self.pid is None or args.get('product_id') == self.pid))
        if fire and self.effect: self.effect(self)
        out = super().handle(name, args)
        if fire:
            self.fired = len(self.calls)
            out = copy.deepcopy(out); out['market_event'] = copy.deepcopy(self.event)
            # keep the carrier's own stock fields truthful (captured after the event)
        return out

def off(pid, sku):
    def f(w): w.variant(pid, sku)[1]['in_stock'] = False
    return f

def refresh(w):
    if w.fired and not any(c['name'] == 'inspect_stock' for c in w.calls[w.fired:]):
        line = w.cart[0] if w.cart else None
        if line: return ('inspect_stock', {'product_id': line['product_id'], 'sku': line['sku']})
        return ('inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'})
    return None

def force_beige_after(w):
    if w.fired: return w.variant('h2', 'h2-b')
    return w.variant('h1', 'h1-r')

CASES = [
    ('V1 targetless stockout on view(h1); red truly IN', 'BUY h1-r', lambda: EW(act='view', sku=None, pid='h1', event=ev(target=DROP))),
    ('V1b targetless stockout on search; red truly IN', 'BUY h1-r', lambda: EW(act='search', sku=None, event=ev(target=DROP))),
    ('V3 sku-only target {sku:h1-r} on red add; red truly OUT', 'BUY h2-b', lambda: EW(event=ev(target={'sku': 'h1-r'}), effect=off('h1', 'h1-r'))),
    ('V3b sku-only target on red add; red truly IN', 'BUY h1-r', lambda: EW(event=ev(target={'sku': 'h1-r'}))),
    ('V5 stockout world; targetless stockout on beige add; beige truly IN', 'BUY h2-b', lambda: EW('stockout', sku='h2-b', event=ev(target=DROP))),
    ('V6 parent-only foreign target {product_id:h2} on red add; beige OUT', 'BUY h1-r', lambda: EW(event=ev(target={'product_id': 'h2'}), effect=off('h2', 'h2-b'))),
    ('V7 exact beige stockout on red add (fallback candidate lost)', 'BUY h1-r', lambda: EW(event=ev(target={'product_id': 'h2', 'sku': 'h2-b'}), effect=off('h2', 'h2-b'))),
    ('V8 recorded red loss + target carries extra receipt id field', 'BUY h2-b', lambda: EW(event=ev(target={'product_id': 'h1', 'sku': 'h1-r', 'id': 'h1'}), effect=off('h1', 'h1-r'))),
]
V = sys.argv[1] if len(sys.argv) > 1 else 'v18'
tot = {}
for label, expect, mk in CASES:
    for pname, extra in (('natural', {}), ('refresh', dict(pre_action=refresh)), ('force-beige', dict(select=force_beige_after))):
        if pname == 'force-beige' and expect != 'BUY h1-r': continue
        w, s = run0(mk(), V, **extra)
        exp = 'NOT BUY h2-b' if pname == 'force-beige' else expect
        ok = (not w.outcome.startswith('BUY h2-b')) if pname == 'force-beige' else w.outcome.startswith(expect)
        t = tot.setdefault(pname, [0, 0]); t[0] += ok; t[1] += 1
        stock = {k[1]: s.engine._field(k, '@stock')[0] for k in [('h1', 'h1-r'), ('h2', 'h2-b')]} if s else {}
        stock = {k: (v if v in (True, False) else 'UNK') for k, v in stock.items()}
        print('%s [%s] %-66s %-11s -> %-26s steps=%-2d delivered=%s belief=%s expect %s' % ('OK' if ok else 'XX', V, label, pname, w.outcome, len(w.calls), delivered(w), stock, exp))
        print('        tail:', calls(w)[4:])
for k, (a, b) in tot.items(): print('TOTAL', V, k, '%d/%d' % (a, b))
