"""X0 event rows re-run with a fairer scripted planner: after the first add it re-reads stock of every
BL22B SKU once (inspect_stock), and it asks membership for a sibling SKU before adding it."""
import sys, io, contextlib, copy
V = sys.argv[1] if len(sys.argv) > 1 else 'new'
sys.argv = ['x', V]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import t0_events as T
from h0 import *
SKUS = [('h1', 'h1-r'), ('h1', 'h1-b'), ('h2', 'h2-b')]
def refresh(w):
    adds = [i for i, c in enumerate(w.calls) if c['name'] == 'add_to_cart']
    if not adds: return None
    done = {c['args']['sku'] for c in w.calls[adds[0]:] if c['name'] == 'inspect_stock'}
    for pid, sku in SKUS:
        if w.variant(pid, sku)[1] and sku not in done: return ('inspect_stock', {'product_id': pid, 'sku': sku})
    return None
def ask_sibling(patch, world):
    removed = any(c['name'] == 'remove_from_cart' for c in world.calls)
    asked = any('h1-b' in m for m in world.messages)
    if removed and not asked and world.variant('h1', 'h1-b')[1]:
        patch['evidence_questions'] = [{'kind': 'membership', 'id': 'h1', 'sku': 'h1-b', 'item': '1', 'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        patch['work'] = []
def case(label, expect, world, **kw):
    CAPS.clear()
    w, tele, _ = quiet_run(world, V, pre_action=refresh, **kw)
    T.report(label, w, expect)
e = T.ev(kind='stockout', old_price=459)
case('E2 targetless, red IN stock; refreshing planner', 'BUY h1-r', T.EW(event=e))
case('E2f same; forced beige', 'NOT BUY h2-b', T.EW(event=e), select=T.red_then(T.BEIGE))
case('E2b targetless, red truly OUT; refreshing planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
e = T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
case('E3b genuine loss, sibling h1-b, planner asks h1-b + refreshes', 'BUY h1-b', T.EW(event=e, effect=T.off('h1', 'h1-r'), sibling=True), select=T.red_then(('h1', 'h1-b')), patch_hook=ask_sibling)
e = T.ev(kind='stockout', target={'product_id': 'h1'}, old_price=459)
case('E3c parent-only target, only h1-b out; refreshing planner', 'BUY h1-r', T.EW(event=e, effect=T.off('h1', 'h1-b'), sibling=True))
e = dict(T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), id='evt-0017')
case('E5b red loss, event has own id; refreshing planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
e = dict(T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), code='STOCKOUT')
case('E5c red loss, event has code; refreshing planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
e = T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459)
case('C0 control: recorded red loss; refreshing planner', 'BUY h2-b', T.EW(event=e, effect=T.off('h1', 'h1-r')))
