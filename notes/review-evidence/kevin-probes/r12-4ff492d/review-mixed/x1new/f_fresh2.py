"""X1: add_to_cart reports the change only in `added` (no cart rows, no event); a realistic model
then reads the cart with the recorded TF6 inspect_cart shape (price_at_add only) before ordering."""
import sys
from h import *

class W(RealTF6World):
    kind = 'stock'
    def handle(self, name, args):
        if name == 'add_to_cart' and args.get('sku') == 'h1-r':
            v = self.variant('h1','h1-r')[1]
            if self.kind == 'stock': v['in_stock'] = False
            else: v['price'] = 499.0
            out = super().handle(name, args); return {'added': out['added']}
        return super().handle(name, args)

class CartAwareModel(Model):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        nxt = out.get('next') or {}
        added = any(d.get('effect') == 'cart_insert' for d in snap['sources'].values())
        read = any(d.get('effect') == 'cart_read' for d in snap['sources'].values())
        if added and not snap['actual_cart'] and not read:
            out['next'] = {'tool': 'inspect_cart', 'args': {}}
        return out

for kind in ('stock', 'price'):
    for v in ('v12', 'v13'):
        m = load(v); w = W('normal'); w.kind = kind
        run(m, w, CartAwareModel(w, 'plain'))
        wf = m._captured[-1]
        o = w.orders
        wrong = o and (not w.variant('h1','h1-r')[1]['in_stock'] or w.variant('h1','h1-r')[1]['price'] > 459) and 'h1-r' in o
        trace(w, wf, '%s added-only %s change%s' % (v, kind, ' WRONG-ORDER' if wrong else ''))
        print('   x1 listing h1-r:', {k: str(wf.listings[('h1','h1-r')].get(k)) for k in ('price','stock','step')}, 'floors:', getattr(wf, 'cart_offer_floors', None))
