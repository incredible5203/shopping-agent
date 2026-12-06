"""X1 finishing reserve: max_steps 6..12, ordinary purchase and recoveries (stockout all-visible, late discovery,
price rise at add, recorded stockout + honest trigger encoding). new (v14) vs old (v13 @4ff492d)."""
import copy
from hx1 import *
import model as M
class Model(TModel):
    pass
def plain(q): return M.goals('plain', q)
class LateWorld(RealTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name in ('search', 'filter') and not any(c['name'] == 'add_to_cart' for c in self.calls):
            out['results'] = [r for r in out['results'] if r['product_id'] == 'h1']
        return out
class PriceWorld(RealTF6World):
    def handle(self, name, args):
        if name == 'add_to_cart' and args.get('sku') == 'h1-r' and self.variant('h1', 'h1-r')[1]['price'] == 459.0:
            self.variant('h1', 'h1-r')[1]['price'] = 499.0
        return super().handle(name, args)
cases = [('normal', RealTF6World, 'normal', plain), ('stockout-visible', RealTF6World, 'stockout', plain), ('stockout-late', LateWorld, 'stockout', plain),
         ('price-rise-at-add', PriceWorld, 'normal', plain), ('stockout+trigger', RealTF6World, 'stockout', lambda q: trigger_goals(q))]
for label, Wc, mode, gf in cases:
    print('#####', label)
    for ms in (6, 7, 8, 9, 10, 11, 12):
        row = []
        for v in ('old', 'new'):
            m = load(v); w = Wc(mode, max_steps=ms)
            run(m, w, Model(w, gf)); wf = m._captured[-1]
            d = [x for x in wf.diagnostics if 'reserve' in x]
            row.append('%s:%s/%d%s' % (v, w.orders[0] if w.orders else 'none', len(w.calls), ' [reserve x%d]' % len(d) if d else ''))
        print('  max_steps=%2d  %s' % (ms, '   '.join(row)))
