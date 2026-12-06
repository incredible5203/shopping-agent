"""r15 X1 helpers: wraps Kevin's r14 h1 harness (read-only import), registers the 5963aa9 copy as v15.
Prints only. Orders are recorded with price/stock/cart instead of asserted."""
import sys, copy
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed')
import h1, hx1
from h1 import W1, go, calls, event_steps
from hx1 import trigger_goals, TModel
hx1.VERSIONS['v15'] = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/old/x1_v15.py')
hx1.VERSIONS['v16'] = hx1.VERSIONS['new']

class RW1(W1):
    def __init__(self, mode='normal', **kw):
        super().__init__(mode, **kw); self.order_info = []
    def handle(self, name, args):
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.order_info.append({'sku': args.get('sku'), 'price': v['price'] if v else None, 'in_stock': v['in_stock'] if v else None,
                                    'cart': [l['sku'] for l in self.cart]})
        return super().handle(name, args)
    @property
    def outcome(self):
        if not self.order_info: return 'UNFINISHED'
        o = self.order_info[-1]
        return 'BUY %s@%s%s%s' % (o['sku'], int(o['price']) if o['price'] is not None else None, '' if o['in_stock'] else '[OOS]', '' if o['cart'] == [o['sku']] else '[cart=%s]' % o['cart'])

def force_red(ls):
    return next((l for l in ls if l['id'] == 'h1' and l['sku'] == 'h1-r'), False)

def diag(wf):
    return [d[:80] for d in wf.diagnostics[-2:]]

def fmt(res):
    first = next((n for n, o, s in res if o.startswith('BUY')), None)
    outcomes = {}
    for n, o, s in res: outcomes.setdefault(o, []).append(n)
    mono = first is not None and all(o.startswith('BUY') for n, o, s in res if n >= first)
    return 'min=%s monotone=%s %s' % (first, mono, {k: (v[0], v[-1], len(v)) for k, v in outcomes.items()})
