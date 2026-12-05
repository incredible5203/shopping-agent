"""X1 finishing-reserve guard (03a58df + 492f637): tight max_steps sweeps, v12 vs v13-pre492 vs v13.
(a) TF6 stockout, all products visible from the first search; (b) first search shows only the red listing,
the beige alternative appears only on a re-search after the stockout (late discovery)."""
import sys
from h import *

class LateWorld(RealTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name in ('search', 'filter') and not any(c['name'] == 'add_to_cart' for c in self.calls):
            out['results'] = [r for r in out['results'] if r['product_id'] == 'h1']
        return out

for label, W, mode in (('stockout-all-visible', RealTF6World, 'stockout'), ('normal', RealTF6World, 'normal'), ('stockout-late-discovery', LateWorld, 'stockout')):
    print('#####', label)
    for ms in (7, 8, 9, 10, 11, 12, 13, 14, 16, 30):
        row = []
        for v in ('v12', 'v13pre492', 'v13'):
            m = load(v); w = W(mode, max_steps=ms)
            run(m, w, Model(w, 'plain'))
            wf = m._captured[-1]
            d = [x for x in wf.diagnostics if 'reserve' in x]
            row.append('%s:%s/%d%s' % (v, w.orders[0] if w.orders else 'none', len(w.calls), ' [reserve-block x%d]' % len(d) if d else ''))
        print('  max_steps=%2d  %s' % (ms, '   '.join(row)))
