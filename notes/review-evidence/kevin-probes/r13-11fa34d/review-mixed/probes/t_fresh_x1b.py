"""X1 freshness (X1-N1 pattern) with unfamiliar change shapes: add red -> response carries the change only in an unfamiliar
shape (no current cart rows) -> model reads inspect_cart (recorded shape: price_at_add only) -> model orders red."""
import copy
from hx1 import *
from t_fresh_x1 import W, plain
import model as M

class CartAware(TModel):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        srcs = list(snap['sources'].values())
        added = any(d.get('action', {}).get('tool') == 'add_to_cart' and d['action']['args'].get('sku') == 'h1-r' for d in srcs)
        read = any(d.get('action', {}).get('tool') == 'inspect_cart' for d in srcs)
        if added and not read:
            out['next'] = {'tool': 'inspect_cart', 'args': {}}
        elif added and read and not any(d.get('action', {}).get('tool') in ('inspect_stock', 'remove_from_cart') for d in srcs) and self.calls < 12:
            out['next'] = {'tool': 'place_test_order', 'args': {'product_id': 'h1', 'sku': 'h1-r'}, 'lines': [{'id': 'h1', 'sku': 'h1-r', 'quantity': 1, 'item': '1'}]}
        elif added and read and not any(d.get('action', {}).get('tool') in ('inspect_stock', 'remove_from_cart') for d in srcs):
            out['next'] = {'tool': 'inspect_stock', 'args': {'product_id': 'h1', 'sku': 'h1-r'}}
        return out
for kind in ('string_stock', 'sold_out_event', 'available_false_event', 'price_update_event', 'events_list', 'top_level_event'):
    for v in ('new', 'old'):
        m = load(v); w = W('normal'); w.variant_kind = kind
        run(m, w, CartAware(w, plain)); wf = m._captured[-1]
        red = w.variant('h1', 'h1-r')[1]
        wrong = 'h1-r' in w.orders and (not red['in_stock'] or red['price'] > 459)
        print('%-22s %-3s %s%s' % (kind, v, summary(w, wf).split('\n')[0], '  <-- WRONG ORDER' if wrong else ''))
