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

