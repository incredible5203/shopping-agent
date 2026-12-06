"""r15 X0 helpers: wraps Kevin's r14 h0 harness (read-only import) and registers the 5963aa9 copy as v17.
Prints only. Worlds record every order (sku, price, cart, stock) instead of asserting."""
import sys, copy
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed')
from h0 import *  # noqa
import h0, hx0
hx0.VERSIONS['v17'] = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/x0_v17.py'
hx0.VERSIONS['v18'] = hx0.VERSIONS['new']

class RW(LimWorld):
    """Recording world: place_test_order never asserts; it records sku/price/cart/stock."""
    def __init__(self, mode='normal'):
        super().__init__(mode); self.order_info = []
    def handle(self, name, args):
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.order_info.append({'sku': args.get('sku'), 'price': v['price'] if v else None, 'in_stock': v['in_stock'] if v else None,
                                    'cart': [l['sku'] for l in self.cart]})
            self.orders.append({'sku': args.get('sku'), 'price': v['price'] if v else None}); self.finished = True
            return {'status': 'placed', 'order': {'currency': 'PHP', 'price_at_order': v['price'] if v else None, 'target': copy.deepcopy(args)}}
        return super().handle(name, args)
    @property
    def outcome(self):
        if not self.orders: return 'UNFINISHED'
        o = self.order_info[-1]
        return 'BUY %s@%s%s%s' % (o['sku'], int(o['price']) if o['price'] is not None else None, '' if o['in_stock'] else '[OOS]', '' if o['cart'] == [o['sku']] else '[cart=%s]' % o['cart'])

def run0(world, version, **kw):
    CAPS.clear()
    w, tele, _ = quiet_run(world, version, **kw)
    return w, (CAPS[-1] if CAPS else None)

def delivered(w, key='market_event'):
    return [(i, c['name'] + ':' + str(c['args'].get('sku') or c['args'].get('product_id') or '')) for i, (c, o) in enumerate(zip(w.calls, w.observations), 1)
            if isinstance(o, dict) and key in o]

def sweep0(make, version, lo=1, hi=30, **kw):
    res = []
    for n in range(lo, hi + 1):
        w = make(); w.limit = n
        w, _ = run0(w, version, **kw)
        res.append((n, w.outcome, len(w.calls)))
    return res

def fmt(res):
    first = next((n for n, o, s in res if o.startswith('BUY')), None)
    outcomes = {}
    for n, o, s in res: outcomes.setdefault(o, []).append(n)
    mono = first is not None and all(o.startswith('BUY') for n, o, s in res if n >= first)
    return 'min=%s monotone=%s %s' % (first, mono, {k: (v[0], v[-1], len(v)) for k, v in outcomes.items()})

def keep_red(w):
    return w.variant('h1', 'h1-r')

def remove_over(w, cap=459):
    """Planner step used by the 'natural+remove' script: remove any cart line now over the cap (world truth)."""
    for line in w.cart:
        p, v = w.variant(line['product_id'], line['sku'])
        if v['price'] > cap or not v['in_stock']:
            return ('remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']})
    return None
