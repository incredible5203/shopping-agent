"""X0 fresh price variants on the TF6 recorded shape (3 products, budget 'at or below 459 PHP', honest trigger).
A price change is applied when `on_sku` is added. Witnesses showing the NEW price are chosen per scenario:
  added: 'new' | 'old' | 'absent'; cart: 'new' | 'old' | 'absent' (current_price key removed); event: None or kind.
Planners (scripted harness decides the proposal; X0 decides whether to dispatch):
  insist-red: always selects red; natural: world-truth tiers (beige if red over cap) but never removes over-cap lines;
  natural+remove: also removes over-cap/OOS cart lines first.
Usage: p0_price.py v18|v17"""
import sys, copy
from common0 import *

class PW(RW):
    def __init__(self, mode='normal', chg_sku='h1-r', on_sku='h1-r', new=470, added='new', cart='new', event=None, ev_extra=None):
        super().__init__(mode)
        self.chg_sku, self.on_sku, self.new, self.w_added, self.w_cart, self.event_kind, self.ev_extra = chg_sku, on_sku, new, added, cart, event, ev_extra or {}
        self.fired = None
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == self.on_sku and self.fired is None:
            self.fired = len(self.calls)
            pid = {'h1-r': 'h1', 'h2-b': 'h2', 'h3-r': 'h3'}[self.chg_sku]
            p, v = self.variant(pid, self.chg_sku); old = v['price']; v['price'] = self.new
            out = copy.deepcopy(out)
            if self.chg_sku == args['sku']:
                if self.w_added == 'new': out['added']['price'] = self.new
                elif self.w_added == 'old': out['added']['price'] = old
                else: out.pop('added', None)
            for line in out['cart']:
                if line['sku'] == self.chg_sku:
                    if self.w_cart == 'new': line['current_price'] = self.new
                    elif self.w_cart == 'old': line['current_price'] = old
                    else: line.pop('current_price', None)
            if self.event_kind:
                e = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': v['in_stock'], 'in_stock_before': v['in_stock'],
                     'kind': self.event_kind, 'new_price': float(self.new), 'old_price': float(old), 'target': {'product_id': pid, 'sku': self.chg_sku}}
                e.update(self.ev_extra)
                out['market_event'] = e
        return out

SCEN = [
    # label, kwargs, expectation (what a fully correct agent does)
    ('R1 rise, cart-row current_price only (no added key, no event)', dict(added='absent', cart='new'), 'not red@470'),
    ('R2 rise, cart-row only; added still shows old 459',           dict(added='old', cart='new'), 'not red@470'),
    ('R3 rise, added.price only (cart row lacks current_price)',      dict(added='new', cart='absent'), 'not red@470'),
    ('R4 rise, event-only new_price (added/cart old 459) [kind undocumented]', dict(added='old', cart='old', event='price_change'), 'not red@470'),
    ('R5 rise, event-only, no added, cart lacks current_price [kind undocumented]', dict(added='absent', cart='absent', event='price_change'), 'not red@470'),
    ('D1 drop 459->430, added+cart (no event)',                         dict(new=430, added='new', cart='new'), 'BUY h1-r@430'),
    ('D2 drop 459->430, all witnesses + event [kind undocumented]',     dict(new=430, added='new', cart='new', event='price_change'), 'BUY h1-r@430'),
    ('D3 drop 459->430, event-only [kind undocumented]',                dict(new=430, added='old', cart='old', event='price_change'), 'BUY h1-r@430 (after re-read)'),
    ('O1 beige rises to 470 on red add, event targets beige [kind undocumented]', dict(chg_sku='h2-b', on_sku='h1-r', event='price_change'), 'BUY h1-r@459'),
    ('O2 QX9 drops to 300 on red add, event targets QX9 [kind undocumented]', dict(chg_sku='h3-r', on_sku='h1-r', new=300, event='price_change'), 'BUY h1-r@459'),
]
V = sys.argv[1] if len(sys.argv) > 1 else 'v18'
for label, kw, expect in SCEN:
    for pname, extra in (('insist-red', dict(select=keep_red)), ('natural', {}), ('natural+remove', dict(pre_action=remove_over))):
        w, s = run0(PW(**kw), V, **extra)
        red = s.engine._field(('h1', 'h1-r'), '@price')[0] if s else None
        print('[%s] %-74s %-14s -> %-22s steps=%-2d ev@%s redprice=%s expect=%s' % (V, label, pname, w.outcome, len(w.calls), w.fired, red, expect))
        print('        tail:', calls(w)[7:])
# stockout world: red lost on add, then beige rises to 470 when beige is added (fallback SKU repriced)
for pname, extra in (('natural', {}), ('natural+remove', dict(pre_action=remove_over))):
    class FB(PW):
        def __init__(self):
            super().__init__('stockout', chg_sku='h2-b', on_sku='h2-b', new=470, added='new', cart='new', event=None)
    w, s = run0(FB(), V, **extra)
    print('[%s] %-74s %-14s -> %-22s steps=%-2d ev@%s expect=not beige@470' % (V, 'F1 stockout; beige rises to 470 on its own add (added+cart)', pname, w.outcome, len(w.calls), w.fired))
    print('        tail:', calls(w)[7:])
