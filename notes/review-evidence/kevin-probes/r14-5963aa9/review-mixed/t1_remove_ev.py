"""Events delivered on remove_from_cart(h1-r) during the recorded TF6 stockout recovery (delivery asserted). X1."""
import sys, io, contextlib
for v in ('new', 'v14'):
    sys.argv = ['x', v]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        import importlib, t1_events as T
        importlib.reload(T)
    e = T.ev(kind='stockout', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399.0)
    T.case('[%s] RM1 recorded loss; foreign QX9 stockout on remove(h1-r)' % v, 'BUY h2-b', T.FW('stockout', extra_events=[('remove_from_cart', 'h1-r', e, T.off('h3', 'h3-r'))]))
    e = T.ev(kind='stockout', target={'product_id': 'h2', 'sku': 'h2-b'}, old_price=459.0)
    T.case('[%s] RM2 recorded loss; BEIGE stockout on remove(h1-r)' % v, 'NOT BUY h2-b', T.FW('stockout', extra_events=[('remove_from_cart', 'h1-r', e, T.off('h2', 'h2-b'))]))
