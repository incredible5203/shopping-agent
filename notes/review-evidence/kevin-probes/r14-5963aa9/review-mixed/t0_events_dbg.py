"""Guard feedback for X0 event rows that did not finish (E2, E2b, E3b, E3c, E4b, E4c, E5b)."""
import sys, io, contextlib
sys.argv = ['x', 'new']
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import t0_events as T
from h0 import *
def dbg(label, world, **kw):
    w, tele = hx0.run(world, 'new', verbose=True, label=label, **kw)
e = T.ev(kind='stockout', old_price=459)
dbg('E2', T.EW(event=e))
dbg('E2b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
e = T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
dbg('E3b', T.EW(event=e, effect=T.off('h1', 'h1-r'), sibling=True), select=T.red_then(('h1', 'h1-b')))
e = T.ev(kind='stockout', target={'product_id': 'h1'}, old_price=459)
dbg('E3c', T.EW(event=e, effect=T.off('h1', 'h1-b'), sibling=True))
e = T.ev(kind='stockout', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399)
dbg('E4b', T.EW(act='view', sku=None, event=e, effect=T.off('h3', 'h3-r')))
dbg('E4c', T.EW(act='message', sku=None, event=e, effect=T.off('h3', 'h3-r')))
e = dict(T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), id='evt-0017')
dbg('E5b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
