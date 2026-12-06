"""Debug X0 V1 (targetless stockout on view(h1)): full calls, refresh targets, floors, stock; plus 1-30 sweep."""
import sys
from ew0 import *
V = sys.argv[1] if len(sys.argv) > 1 else 'v18'
w, s = run0(EW(act='view', sku=None, pid='h1', event=ev(target=DROP)), V)
print(V, w.outcome, len(w.calls), calls(w))
print('refresh targets:', getattr(s, 'stock_refresh_targets', None))
print('candidates:', sorted(s.engine.candidates))
print('floors:', {k: v for k, v in s.offer_floors.items() if k[-1] == 'in_stock'})
print('stock:', {k: s.engine._field(k, '@stock')[0] for k in s.engine.candidates})
print('sweep V1 natural:', fmt(sweep0(lambda: EW(act='view', sku=None, pid='h1', event=ev(target=DROP)), V)))
print('sweep plain normal:', fmt(sweep0(lambda: RW('normal'), V)))
