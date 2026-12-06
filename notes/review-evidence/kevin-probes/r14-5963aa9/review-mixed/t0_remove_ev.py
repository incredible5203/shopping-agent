"""Events delivered on remove_from_cart(h1-r) during the recorded TF6 stockout recovery (delivery asserted). X0."""
import sys, io, contextlib
sys.argv = ['x', 'new']
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import t0_events as T
from h0 import *
class RW(T.EW):
    def __init__(self, ev2, eff2):
        super().__init__('stockout', act='remove_from_cart', sku='h1-r', event=ev2, effect=eff2)
for v in ('new', 'v16'):
    T.V = v
    e = T.ev(kind='stockout', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399)
    T.case('[%s] RM1 recorded loss; foreign QX9 stockout on remove(h1-r)' % v, 'BUY h2-b', RW(e, T.off('h3', 'h3-r')), ask_all=False)
    e = T.ev(kind='stockout', target={'product_id': 'h2', 'sku': 'h2-b'}, old_price=459)
    T.case('[%s] RM2 recorded loss; BEIGE stockout on remove(h1-r)' % v, 'NOT BUY h2-b', RW(e, T.off('h2', 'h2-b')), ask_all=False)
