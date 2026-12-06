"""X0 event-target generality on the TF6 recorded shape, honest practice-wording trigger.
Each row asserts the event was delivered (step, action) and reports X0's final stock belief for red.
'natural' planner = world truth by tiers; 'forced' = red first, then beige h2-b after the first add."""
import sys, copy
from h0 import *

V = sys.argv[1] if len(sys.argv) > 1 else 'new'
EV3 = {'contract_version': 'oro_event_v3', 'in_stock_before': True, 'in_stock_after': False, 'new_price': None, 'currency': 'PHP'}
def ev(**kw):
    e = dict(EV3); e.update(kw); return e

class EW(LimWorld):
    """Delivers `event` (wrapped under `wrap`) once on action `act` (optionally only for `sku`) and applies `effect`."""
    def __init__(self, mode='normal', act='add_to_cart', sku='h1-r', event=None, wrap='market_event', effect=None, sibling=False):
        super().__init__(mode)
        self.act, self.sku, self.event, self.wrap, self.effect, self.done = act, sku, event, wrap, effect, False
        if sibling:  # same product h1 also sells a beige SKU
            self.products[0]['variants'].append({'sku': 'h1-b', 'price': 459, 'currency': 'PHP', 'in_stock': True, 'options': 'beige'})
    def handle(self, name, args):
        if name == 'place_test_order':
            self.order_cart = [l['sku'] for l in self.cart]
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.order_stock = v['in_stock'] if v else None
            self.orders.append({'sku': args.get('sku')}); self.finished = True
            return {'status': 'placed', 'order': {'currency': 'PHP', 'price_at_order': v['price'] if v else None, 'target': copy.deepcopy(args)}}
        fire = not self.done and name == self.act and (self.sku is None or args.get('sku') == self.sku)
        if fire and self.effect: self.effect(self)
        out = super().handle(name, args)
        if fire:
            self.done = True
            out = dict(out)
            if self.wrap == 'events': out['events'] = [copy.deepcopy(self.event)]
            else: out[self.wrap] = copy.deepcopy(self.event)
        return out

def off(pid, sku):
    def f(w): w.variant(pid, sku)[1]['in_stock'] = False
    return f
def price(pid, sku, p):
    def f(w): w.variant(pid, sku)[1]['price'] = p
    return f
def red_then(sku_pid):
    pid, sku = sku_pid
    def sel(w):
        if any(c['name'] == 'add_to_cart' for c in w.calls):
            p, v = w.variant(pid, sku); return (p, v)
        return None
    return sel

def report(label, w, expect):
    s = CAPS[-1]
    keys = [k for k in s.engine.candidates if k[0] in ('h1', 'h2', 'h3')]
    belief = {k[1]: s.engine._field(k, '@stock')[0] for k in sorted(keys)}
    belief = {k: (v if v in (True, False) else 'UNKNOWN') for k, v in belief.items()}
    ok = w.outcome == expect if not expect.startswith('NOT ') else w.outcome != expect[4:]
    order_info = ''
    if w.orders: order_info = ' order_cart=%s ordered_in_stock=%s' % (getattr(w, 'order_cart', None), getattr(w, 'order_stock', None))
    truth = {v['sku']: v['in_stock'] for p in w.products for v in p['variants']}
    print('%-4s %-70s -> %-12s steps=%-2d %s delivered=%s' % ('OK' if ok else 'XX', label, w.outcome, len(w.calls), 'expect ' + expect, event_steps_any(w)))
    print('       X0 belief=%s truth=%s stockout_evidence=%s%s' % (belief, truth, dict(s.stockout_evidence), order_info))
    print('       calls:', calls(w))

def event_steps_any(w):
    out = []
    for i, (c, o) in enumerate(zip(w.calls, w.observations), 1):
        if isinstance(o, dict):
            for k in ('market_event', 'event', 'events'):
                if k in o: out.append((i, c['name'] + ':' + str(c['args'].get('sku') or c['args'].get('product_id')), k))
    return out

def case(label, expect, world, **kw):
    CAPS.clear()
    w, tele, _ = quiet_run(world, V, **kw)
    report(label, w, expect)

BEIGE = ('h2', 'h2-b')
print('##### version', V)
# E1 top-level ids only (no target), foreign product
e = ev(kind='stockout', product_id='h3', sku='h3-r', old_price=399)
case('E1 top-level foreign (no target) on red add; natural', 'BUY h1-r', EW(event=e, effect=off('h3', 'h3-r')))
case('E1f same; planner forces beige', 'NOT BUY h2-b', EW(event=e, effect=off('h3', 'h3-r')), select=red_then(BEIGE))
# E2 no target, no ids; red truly in stock
e = ev(kind='stockout', old_price=459)
case('E2 targetless stockout on red add, red truly IN stock; natural', 'BUY h1-r', EW(event=e))
case('E2f same; planner forces beige', 'NOT BUY h2-b', EW(event=e), select=red_then(BEIGE))
case('E2b targetless stockout on red add, red truly OUT (cart in_stock False)', 'BUY h2-b', EW(event=e, effect=off('h1', 'h1-r')))
# E3 same product, other SKU
e = ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-b'}, old_price=459)
case('E3 sibling SKU h1-b stockout on red add (red in stock); natural', 'BUY h1-r', EW(event=e, effect=off('h1', 'h1-b'), sibling=True))
case('E3f same; planner forces beige h2-b', 'NOT BUY h2-b', EW(event=e, effect=off('h1', 'h1-b'), sibling=True), select=red_then(BEIGE))
e = ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
case('E3b genuine red loss, sibling beige SKU h1-b same product; planner picks h1-b', 'BUY h1-b', EW(event=e, effect=off('h1', 'h1-r'), sibling=True), select=red_then(('h1', 'h1-b')))
e = ev(kind='stockout', target={'product_id': 'h1'}, old_price=459)
case('E3c parent-only target h1 (two SKUs), only h1-b truly out; natural', 'BUY h1-r', EW(event=e, effect=off('h1', 'h1-b'), sibling=True))
# E4 events on reads
e = ev(kind='stockout', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399)
case('E4a foreign event on inspect_stock(h1-r) pre-add; natural', 'BUY h1-r', EW(act='inspect_stock', event=e, effect=off('h3', 'h3-r')), inspect_before_add=True)
case('E4b foreign event on view(h1); natural', 'BUY h1-r', EW(act='view', sku=None, event=e, effect=off('h3', 'h3-r')))
case('E4c foreign event on message reply; natural', 'BUY h1-r', EW(act='message', sku=None, event=e, effect=off('h3', 'h3-r')))
e = ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
def inspect_after_add(w):
    adds = [i for i, c in enumerate(w.calls) if c['name'] == 'add_to_cart']
    if adds and not any(c['name'] == 'inspect_stock' for c in w.calls[adds[0]:]) and any(l['sku'] == 'h1-r' for l in w.cart):
        return ('inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'})
    return None
case('E4d genuine red loss first seen on inspect_stock AFTER add (red in cart)', 'BUY h2-b', EW(act='inspect_stock', event=e, effect=off('h1', 'h1-r')), pre_action=inspect_after_add)
# E5 event wrappers / own ids
e = ev(kind='stockout', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399)
case('E5a foreign event inside events[] list on red add; natural', 'BUY h1-r', EW(event=e, wrap='events', effect=off('h3', 'h3-r')))
e = dict(ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), id='evt-0017')
case('E5b recorded red loss but event carries its own id "evt-0017"', 'BUY h2-b', EW(event=e, effect=off('h1', 'h1-r')))
e = dict(ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), code='STOCKOUT')
case('E5c recorded red loss but event carries code "STOCKOUT"', 'BUY h2-b', EW(event=e, effect=off('h1', 'h1-r')))
e = ev(kind='out_of_stock', target={'id': 'h1', 'variant_id': 'h1-r'}, old_price=459)
case('E5d red loss, kind out_of_stock, target {id, variant_id}', 'BUY h2-b', EW(event=e, effect=off('h1', 'h1-r')))
e = ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
case('E5e red loss delivered under key "event" (not market_event)', 'BUY h2-b', EW(event=e, wrap='event', effect=off('h1', 'h1-r')))
# E6 price events
e = ev(kind='price_change', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459, new_price=470, in_stock_after=True)
case('E6 red price rises to 470 (>459) on add; natural (harness picks beige)', 'NOT BUY h1-r', EW(event=e, effect=price('h1', 'h1-r', 470)))
def keep_red(w):
    p, v = w.variant('h1', 'h1-r'); return (p, v)
case('E6r same; planner insists on red', 'NOT BUY h1-r', EW(event=e, effect=price('h1', 'h1-r', 470)), select=keep_red)
e = ev(kind='price_change', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399, new_price=420, in_stock_after=True)
case('E6b foreign price change on red add; natural', 'BUY h1-r', EW(event=e, effect=price('h3', 'h3-r', 420)))
