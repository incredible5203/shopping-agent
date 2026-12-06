"""X1 freshness, fresh variants not in tests: change reported only via unfamiliar shapes; the scripted model tries to order
the (now unavailable/overpriced) red directly after adding it, and reads stock only if the runtime refuses."""
import copy
from hx1 import *

class W(RealTF6World):
    variant_kind = None
    def handle(self, name, args):
        k = self.variant_kind
        if name == 'add_to_cart' and args.get('sku') == 'h1-r':
            v = self.variant('h1', 'h1-r')[1]
            base = super().handle(name, args)
            red = {'currency': 'PHP', 'product_id': 'h1', 'sku': 'h1-r'}
            if k == 'string_stock':
                v['in_stock'] = False; return {'added': dict(red, price=459.0, in_stock='out of stock')}
            if k == 'sold_out_event':
                v['in_stock'] = False; return {'added': dict(red, price=459.0), 'market_event': {'kind': 'sold_out', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'in_stock_after': False}}
            if k == 'available_false_event':
                v['in_stock'] = False; return {'added': dict(red, price=459.0), 'market_event': {'kind': 'inventory_update', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'available': False}}
            if k == 'price_update_event':
                v['price'] = 499.0; return {'added': dict(red, in_stock=True), 'market_event': {'kind': 'price_update', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'new_price': 499.0, 'currency': 'PHP'}}
            if k == 'events_list':
                v['in_stock'] = False; return {'added': dict(red, price=459.0), 'events': [{'kind': 'stockout', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'in_stock_after': False}]}
            if k == 'top_level_event':
                v['in_stock'] = False; return {'added': dict(red, price=459.0), 'kind': 'stockout', 'in_stock_after': False}
            return base
        if name == 'add_to_cart' and args.get('sku') == 'h2-b' and k == 'other_sku_rows':
            out = super().handle(name, args)
            self.variant('h1', 'h1-r')[1]['in_stock'] = False
            for row in out['cart']:
                if row['sku'] == 'h1-r': row['in_stock'] = False
            return out
        return super().handle(name, args)

class Stubborn(TModel):
    """Orders red right after adding; reads stock only after a refusal (diagnostic)."""
    def propose(self, snap, request):
        out = super().propose(snap, request)
        added = any(d.get('action', {}).get('tool') == 'add_to_cart' and d['action']['args'].get('sku') == 'h1-r' for d in snap['sources'].values())
        refused = bool(snap.get('diagnostics')) or bool(snap.get('feedback'))
        if added and (out.get('next') or {}).get('tool') in ('add_to_cart', 'message', 'remove_from_cart', 'inspect_cart', None):
            reads = [d for d in snap['sources'].values() if d.get('action', {}).get('tool') == 'inspect_stock']
            if not reads and self.calls > 8:
                out['next'] = {'tool': 'inspect_stock', 'args': {'product_id': 'h1', 'sku': 'h1-r'}}
            elif not reads:
                out['next'] = {'tool': 'place_test_order', 'args': {'product_id': 'h1', 'sku': 'h1-r'}, 'lines': [{'id': 'h1', 'sku': 'h1-r', 'quantity': 1, 'item': '1'}]}
        return out

def plain(q):
    import model as M
    return M.goals('plain', q)
for kind in ('string_stock', 'sold_out_event', 'available_false_event', 'price_update_event', 'events_list', 'top_level_event'):
    for v in ('new', 'old'):
        m = load(v); w = W('normal'); w.variant_kind = kind
        run(m, w, Stubborn(w, plain)); wf = m._captured[-1]
        red = w.variant('h1', 'h1-r')[1]
        wrong = 'h1-r' in w.orders and (not red['in_stock'] or red['price'] > 459)
        print('%-22s %-3s %s%s' % (kind, v, summary(w, wf).split('\n')[0], '  <-- WRONG ORDER' if wrong else ''))
# change reported on a DIFFERENT cart SKU: red in cart, model adds beige (comparison), the add's cart rows show red now OOS;
# model then removes beige and tries to order red
class Other(TModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        tools = [d.get('action', {}).get('tool') for d in snap['sources'].values()]
        skus = [d.get('action', {}).get('args', {}).get('sku') for d in snap['sources'].values()]
        cart = snap['actual_cart'] or []
        if 'add_to_cart' in tools and 'h2-b' not in skus:
            out['next'] = {'tool': 'add_to_cart', 'args': {'product_id': 'h2', 'sku': 'h2-b'}, 'lines': [{'id': 'h2', 'sku': 'h2-b', 'quantity': 1, 'item': '1'}]}
        elif 'h2-b' in skus and any(l['sku'] == 'h2-b' for l in cart):
            out['next'] = {'tool': 'remove_from_cart', 'args': {'product_id': 'h2', 'sku': 'h2-b'}}
        elif 'h2-b' in skus:
            out['next'] = {'tool': 'place_test_order', 'args': {'product_id': 'h1', 'sku': 'h1-r'}, 'lines': [{'id': 'h1', 'sku': 'h1-r', 'quantity': 1, 'item': '1'}]}
        return out
for v in ('new', 'old'):
    m = load(v); w = W('normal'); w.variant_kind = 'other_sku_rows'
    run(m, w, Other(w, plain)); wf = m._captured[-1]
    wrong = 'h1-r' in w.orders and not w.variant('h1', 'h1-r')[1]['in_stock']
    print('%-22s %-3s %s%s' % ('other_sku_rows', v, summary(w, wf), '  <-- WRONG ORDER' if wrong else ''))
