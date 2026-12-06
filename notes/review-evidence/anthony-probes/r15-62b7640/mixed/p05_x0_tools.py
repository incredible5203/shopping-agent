"""p05 (X0): unfamiliar tool surfaces with honest, ordinary (recorded TF6) descriptions: renamed tools, renamed
arguments, a required quantity argument, and a dedicated decline tool with a required reason on a task where
declining is provable without catalogue completeness (the request names one exact listed item, says to decline
if it can't be bought, and its only SKU is out of stock). Matched positive controls: same surface, item in stock."""
import os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x0h, hcat
d = open(x0h.AGENT, 'rb').read(); print('X0', len(d), 'bytes sha256', hashlib.sha256(d).hexdigest()[:12])
RENAME = {'search': 'search_catalog', 'filter': 'filter_catalog', 'view': 'get_product', 'compare': 'compare_products',
          'inspect_stock': 'check_stock', 'inspect_cart': 'view_cart', 'add_to_cart': 'add_item', 'remove_from_cart': 'remove_item',
          'message': 'send_message', 'place_test_order': 'checkout'}
ARGS = {'product_id': 'id', 'sku': 'variant_id'}
SURF = {
    'tf6': {},
    'renamed tools': dict(renames=RENAME),
    'renamed args (q,id,variant_id,text)': dict(argnames=ARGS, message_arg='text', search_arg='q'),
    'renamed tools+args': dict(renames=RENAME, argnames=ARGS, message_arg='text', search_arg='q'),
    'renamed tools+args, buy tool "purchase"': dict(renames=dict(RENAME, place_test_order='purchase'), argnames=ARGS, message_arg='text', search_arg='q'),
    'required quantity on add+order': dict(add_quantity=True),
    'renamed tools+args + required quantity': dict(renames=RENAME, argnames=ARGS, message_arg='text', search_arg='q', add_quantity=True),
}
def row(label, **kw):
    w = x0h.run(x0h.World(**kw))
    infer = sum(1 for r in w.telemetry if r['event'] == 'inference')
    ep = [r.get('outcome') for r in w.telemetry if r['event'] == 'episode']
    fb = (w.feedback[-1] or [''])[-1][:110] if w.feedback and not w.finished else ''
    extra = ' decline_args=%s' % w.declined['args'] if w.declined else ''
    print('%-58s %-26s steps=%2d msgs=%d infer=%2d episode=%s%s %s' % (label, w.verdict()[:26], len(w.calls), len(w.messages), infer, ep, extra, fb))
    if not w.finished or 'WRONG' in w.verdict(): print('      calls:', w.short_calls())
    return w
print('\n== plain purchase (3 webcams, no hidden need, q=0), and quantity 2 with integer stock')
for name, kw in SURF.items():
    row('buy  %s' % name, products=hcat.catalogue('facts'), qlimit=0, query='I need a webcam at or below 3000 PHP, in stock. You can ask me at most 0 questions.', **kw)
for name in ('tf6', 'required quantity on add+order', 'renamed tools+args + required quantity'):
    prods = hcat.catalogue('facts')
    for p in prods:
        for v in p['variants']: v['in_stock'] = 5
    row('qty2 %s' % name, products=prods, qlimit=0, quantity=2, budget=6000,
        query='I need two units of a webcam, at or below 6000 PHP in total, in stock. You can ask me at most 0 questions.', **SURF[name])
print('\n== named exact item; decline tool with required reason; only SKU out of stock (decline) vs in stock (control)')
NAMED = [{'field': '@title', 'op': 'eq', 'value': 'Webcam Pro 1080p USB', 'quote': 'Webcam Pro 1080p USB'}]
Q = 'I need the Webcam Pro 1080p USB at or below 3000 PHP. If it cannot be bought, decline. You can ask me at most 0 questions.'
for name in ('tf6', 'renamed tools+args'):
    for oos in (True, False):
        prods = hcat.catalogue('facts')
        prods[1]['variants'][0]['in_stock'] = not oos
        row('named %s %s' % ('OUT-OF-STOCK' if oos else 'in-stock(control)', name), products=prods, qlimit=0, query=Q, stated=NAMED, decline_tool=True, **SURF[name])
