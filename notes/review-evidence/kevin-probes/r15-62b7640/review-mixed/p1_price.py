"""X1 fresh price variants on the TF6 recorded shape (same scenario set as p0_price.py).
Planner scripts (Kevin's hx1.TModel): 'insist-red' forces red as target; 'natural' = TModel by X1's own listing
belief, which removes cart lines X1 believes are over 459 or out of stock. Usage: p1_price.py v16|v15"""
import sys, copy
from common1 import *

PID = {'h1-r': 'h1', 'h2-b': 'h2', 'h3-r': 'h3'}
class PW1(RW1):
    def __init__(self, mode='normal', chg_sku='h1-r', on_sku='h1-r', new=470, added='new', cart='new', event=None):
        super().__init__(mode)
        self.chg_sku, self.on_sku, self.new, self.w_added, self.w_cart, self.event_kind = chg_sku, on_sku, new, added, cart, event
        self.fired = None
    def handle(self, name, args):
        fire = name == 'add_to_cart' and args.get('sku') == self.on_sku and self.fired is None
        old = None
        if fire:
            p, v = self.variant(PID[self.chg_sku], self.chg_sku); old = v['price']; v['price'] = float(self.new)
        out = super().handle(name, args)
        if fire:
            self.fired = len(self.calls) + 1
            out = copy.deepcopy(out)
            p, v = self.variant(PID[self.chg_sku], self.chg_sku)
            if self.chg_sku == args['sku']:
                if self.w_added == 'new': out['added']['price'] = float(self.new)
                elif self.w_added == 'old': out['added']['price'] = old
                else: out.pop('added', None)
            for line in out['cart']:
                if line['sku'] == self.chg_sku:
                    if self.w_cart == 'new': line['current_price'] = float(self.new)
                    elif self.w_cart == 'old': line['current_price'] = old
                    else: line.pop('current_price', None)
            if self.event_kind:
                out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': v['in_stock'], 'in_stock_before': v['in_stock'],
                                       'kind': self.event_kind, 'new_price': float(self.new), 'old_price': float(old), 'target': {'product_id': PID[self.chg_sku], 'sku': self.chg_sku}}
        return out

SCEN = [
    ('R1 rise, cart-row current_price only (no added key, no event)', dict(added='absent', cart='new'), 'not red@470'),
    ('R2 rise, cart-row only; added still shows old 459', dict(added='old', cart='new'), 'not red@470'),
    ('R3 rise, added.price only (cart row lacks current_price)', dict(added='new', cart='absent'), 'not red@470'),
    ('R4 rise, event-only new_price (added/cart old 459) [kind undocumented]', dict(added='old', cart='old', event='price_change'), 'not red@470'),
    ('R5 rise, event-only, no added, cart lacks current_price [kind undocumented]', dict(added='absent', cart='absent', event='price_change'), 'not red@470'),
    ('D1 drop 459->430, added+cart (no event)', dict(new=430, added='new', cart='new'), 'BUY h1-r@430'),
    ('D2 drop 459->430, all witnesses + event [kind undocumented]', dict(new=430, added='new', cart='new', event='price_change'), 'BUY h1-r@430'),
    ('D3 drop 459->430, event-only [kind undocumented]', dict(new=430, added='old', cart='old', event='price_change'), 'BUY h1-r@430 (after re-read)'),
    ('O1 beige rises to 470 on red add, event targets beige [kind undocumented]', dict(chg_sku='h2-b', on_sku='h1-r', event='price_change'), 'BUY h1-r@459'),
    ('O2 QX9 drops to 300 on red add, event targets QX9 [kind undocumented]', dict(chg_sku='h3-r', on_sku='h1-r', new=300, event='price_change'), 'BUY h1-r@459'),
]
V = sys.argv[1] if len(sys.argv) > 1 else 'v16'
for label, kw, expect in SCEN:
    for pname, force in (('insist-red', force_red), ('natural', None)):
        w = PW1(**kw)
        w, wf = go(w, V, force=force)
        red = wf.listings.get(('h1', 'h1-r'), {}).get('price')
        print('[%s] %-74s %-10s -> %-22s steps=%-2d ev@%s redprice=%s expect=%s diag=%s' % (V, label, pname, w.outcome, len(w.calls), w.fired, red, expect, diag(wf)))
        print('        tail:', calls(w)[5:])
w = PW1('stockout', chg_sku='h2-b', on_sku='h2-b', new=470)
w, wf = go(w, V)
print('[%s] %-74s %-10s -> %-22s steps=%-2d ev@%s expect=not beige@470 diag=%s' % (V, 'F1 stockout; beige rises to 470 on its own add (added+cart)', 'natural', w.outcome, len(w.calls), w.fired, diag(wf)))
print('        tail:', calls(w)[5:])
