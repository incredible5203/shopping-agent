"""X0 targetless / own-id events with a planner that re-VIEWS every product (and re-reads BL22B stock) after the first add."""
import sys, io, contextlib
V = sys.argv[1] if len(sys.argv) > 1 else 'new'
sys.argv = ['x', V]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import t0_events as T
from h0 import *
def reread(w):
    adds = [i for i, c in enumerate(w.calls) if c['name'] == 'add_to_cart']
    if not adds: return None
    after = w.calls[adds[0]:]
    for p in w.products:
        if not any(c['name'] == 'view' and c['args']['product_id'] == p['product_id'] for c in after): return ('view', {'product_id': p['product_id']})
    for pid, sku in [('h1', 'h1-r'), ('h2', 'h2-b')]:
        if not any(c['name'] == 'inspect_stock' and c['args']['sku'] == sku for c in after): return ('inspect_stock', {'product_id': pid, 'sku': sku})
def case(label, expect, world, **kw):
    CAPS.clear()
    w, tele, _ = quiet_run(world, V, pre_action=reread, **kw)
    T.report(label, w, expect)
e = T.ev(kind='stockout', old_price=459)
case('E2 targetless, red IN stock; re-view planner', 'BUY h1-r', T.EW(event=e))
case('E2f same; forced beige', 'NOT BUY h2-b', T.EW(event=e), select=T.red_then(T.BEIGE))
case('E2b targetless, red truly OUT; re-view planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
e = dict(T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), id='evt-0017')
case('E5b red loss, event has own id; re-view planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
e = T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
case('C0 control recorded loss; re-view planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
