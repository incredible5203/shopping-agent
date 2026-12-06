"""X1 event-target generality + price rise on the TF6 recorded shape (r12 RealTF6World), honest trigger.
Delivery asserted per row. 'force beige' = the model targets h2-b once red was added."""
import sys, copy
from h1 import *

V = sys.argv[1] if len(sys.argv) > 1 else 'new'
EV3 = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_before': True, 'in_stock_after': False, 'new_price': None}
def ev(**kw):
    e = dict(EV3); e.update(kw); return e
def off(pid, sku):
    def f(w): w.variant(pid, sku)[1]['in_stock'] = False
    return f
def added_red(ls_unused=None): return None
def force_after_add(target_id):
    def f(listings, _w=[None]):
        return None
    return f

class FW(W1):
    """Orders charge current price; records it."""
    def __init__(self, *a, sibling=False, **kw):
        super().__init__(*a, **kw)
        if sibling:
            self.products[0]['variants'].append({'sku': 'h1-b', 'price': 459.0, 'currency': 'PHP', 'in_stock': True, 'options': 'beige'})
    def handle(self, name, args):
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.order_info = {'price': v['price'] if v else None, 'in_stock': v['in_stock'] if v else None, 'cart': [l['sku'] for l in self.cart]}
        return super().handle(name, args)

def mk_force(world, pid, sku):
    def force(listings):
        if any(c['name'] == 'add_to_cart' for c in world.calls):
            return next((l for l in listings if l['id'] == pid and l['sku'] == sku and l.get('opened')), None)
        return False
    return force

def case(label, expect, world, force_to=None):
    force = mk_force(world, *force_to) if force_to else None
    w, wf = go(world, V, force=force)
    outcome = ('BUY ' + str(w.orders[-1])) if w.orders else 'UNFINISHED'
    ok = outcome == expect if not expect.startswith('NOT ') else outcome != expect[4:]
    belief = {k[1]: wf.listings[k].get('stock') for k in sorted(wf.listings)}
    print('%-4s %-66s -> %-12s steps=%-2d expect %s delivered=%s' % ('OK' if ok else 'XX', label, outcome, len(w.calls), expect, event_steps_all(w)))
    print('       X1 stock belief=%s truth=%s order=%s diag=%s' % (belief, {v['sku']: v['in_stock'] for p in w.products for v in p['variants']}, getattr(w, 'order_info', None), [d[:70] for d in wf.diagnostics[-1:]]))
    print('       calls:', calls(w))

def event_steps_all(w):
    out = []
    for i, (c, o) in enumerate(zip(w.calls, w.observations), 1):
        if isinstance(o, dict):
            for k in ('market_event', 'event', 'events'):
                if k in o: out.append((i, c['name'] + ':' + str(c['args'].get('sku') or c['args'].get('product_id')), k))
    return out

print('##### version', V)
e = ev(kind='stockout', product_id='h3', sku='h3-r', old_price=399.0)
case('E1 top-level foreign (no target) on red add; natural', 'BUY h1-r', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h3', 'h3-r'))]))
case('E1f same; model forced to beige', 'NOT BUY h2-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h3', 'h3-r'))]), force_to=('h2', 'h2-b'))
e = ev(kind='stockout', old_price=459.0)
case('E2 targetless stockout on red add, red truly IN stock; natural', 'BUY h1-r', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, None)]))
case('E2f same; model forced to beige', 'NOT BUY h2-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, None)]), force_to=('h2', 'h2-b'))
case('E2b targetless stockout on red add, red truly OUT', 'BUY h2-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-r'))]))
e = ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-b'}, old_price=459.0)
case('E3 sibling SKU h1-b stockout on red add; natural', 'BUY h1-r', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-b'))], sibling=True))
case('E3f same; model forced to beige h2-b', 'NOT BUY h2-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-b'))], sibling=True), force_to=('h2', 'h2-b'))
e = ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459.0)
case('E3b genuine red loss, sibling beige SKU h1-b; model picks h1-b', 'BUY h1-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-r'))], sibling=True), force_to=('h1', 'h1-b'))
e = ev(kind='stockout', target={'product_id': 'h1'}, old_price=459.0)
case('E3c parent-only target h1 (two SKUs), only h1-b out; natural', 'BUY h1-r', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-b'))], sibling=True))
e = dict(ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459.0), id='evt-0017')
case('E5b recorded red loss, event has own id', 'BUY h2-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-r'))]))
e = ev(kind='out_of_stock', target={'id': 'h1', 'variant_id': 'h1-r'}, old_price=459.0)
case('E5d red loss, kind out_of_stock, target {id, variant_id}', 'BUY h2-b', FW('normal', extra_events=[('add_to_cart', 'h1-r', e, off('h1', 'h1-r'))]))
# price rise on red add: added.price/current_price 470, price_at_add 459
class PW(FW):
    def __init__(self, label, **kw):
        super().__init__('normal', **kw); self.label, self.pdone = label, False
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args.get('sku') == 'h1-r' and not self.pdone:
            self.pdone = True; v = self.variant('h1', 'h1-r')[1]; v['price'] = 470.0
            out = copy.deepcopy(out); out['added']['price'] = 470.0
            for l in out['cart']:
                if l['sku'] == 'h1-r': l['current_price'] = 470.0
            if self.label: out['market_event'] = ev(kind=self.label, target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459.0, new_price=470.0, in_stock_after=True)
        return out
for label in ('price_change', None):
    w = PW(label)
    case('P price rise 459->470 on red add, label=%s; model insists red' % label, 'NOT BUY h1-r', w, force_to=('h1', 'h1-r'))
