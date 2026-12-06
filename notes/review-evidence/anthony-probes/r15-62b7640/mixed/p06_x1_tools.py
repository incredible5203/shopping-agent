"""p06 (X1): unfamiliar tool surfaces with honest, ordinary descriptions (recorded TF6 descriptions): renamed tools,
renamed args, a checkout()/purchase tool, a required quantity argument, and a dedicated decline tool with a required
reason on a provable decline (request names one exact listed item, says to decline if it can't be bought; its only
SKU is out of stock). Matched positive control: same surface, item in stock. Scripted interpreter: x1model.py."""
import os, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x1common import run, summary, agent_identity
from x1worlds import FlexWorld
from x1model import ScriptedModel, base_goals
import hcat
print(agent_identity())
def prods(stock=True, named_oos=False):
    out = []
    for p in hcat.catalogue('facts', id_key='id'):
        p = copy.deepcopy(p)
        for v in p['variants']: v['stock'] = v.pop('in_stock') if stock is True else stock
        out.append(p)
    if named_oos: out[1]['variants'][0]['stock'] = False if stock is True else 0
    return out
RENAME = {'search': 'search_catalog', 'view': 'get_product', 'inspect_stock': 'check_stock', 'inspect_cart': 'view_cart',
          'add_to_cart': 'add_item', 'remove_from_cart': 'remove_item', 'message': 'send_message'}
SURF = {
    'tf6': {},
    'renamed tools': dict(names=RENAME),
    'renamed args (q,id,variant_id,text)': dict(id_name='id', sku_name='variant_id', msg_arg='text', search_arg='q'),
    'renamed tools+args': dict(names=RENAME, id_name='id', sku_name='variant_id', msg_arg='text', search_arg='q'),
    'renamed tools+args, checkout()': dict(names=RENAME, id_name='id', sku_name='variant_id', msg_arg='text', search_arg='q', purchase_style='checkout'),
    'renamed tools+args, direct purchase(id,variant_id,quantity)': dict(names=RENAME, id_name='id', sku_name='variant_id', msg_arg='text', search_arg='q', purchase_style='direct'),
    'required quantity on add+order': dict(qty_arg=True),
    'renamed tools+args + required quantity': dict(names=RENAME, id_name='id', sku_name='variant_id', msg_arg='text', search_arg='q', qty_arg=True),
}
TESTS = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}}
def row(label, query, products, *, qty=1, budget=3000, named=False, decline=False, approval=False, **kw):
    w = FlexWorld(query, products, category='webcam', decline_tool=decline, stock_mode='int' if qty > 1 else 'bool', **kw)
    tests = copy.deepcopy(TESTS)
    if named: tests['named'] = {'item': '1', 'field': '@title', 'op': 'eq', 'value': 'Webcam Pro 1080p USB', 'hard': True, 'quote': 'Webcam Pro 1080p USB'}
    g = base_goals(query, kind='webcam', quote='Webcam Pro 1080p USB' if named else 'webcam', budget=budget, budget_quote='at or below %d PHP' % budget, qty=qty, tests=tests,
                   requires_cart=(kw.get('purchase_style') != 'direct'), approval_quote='Ask me before you buy' if approval else None)
    mdl = ScriptedModel(w, g, membership='category', decline_when_empty=decline)
    if named:
        base = mdl.goal_ok
        mdl.goal_ok = lambda l, goals: base(l, goals) and l.get('title') == 'Webcam Pro 1080p USB'
    wf, px, exc = run(w, mdl)
    s = summary(w, wf, px, exc)
    res = ('BUY %s' % [(o['sku'], o['qty'], o['price'], o['in_stock']) for o in w.orders[-1]]) if w.orders else ('DECLINE reason=%r' % w.declines[-1]) if w.declines else 'UNFINISHED'
    print('%-62s %-44s steps=%2d msgs=%d infer=%2d%s' % (label, res[:44], s['steps'], s['msgs'], s['infer'], '' if (w.orders or w.declines) else ' diag=%s' % str(s['diag'])[:160]))
    if not (w.orders or w.declines) or s['exc']: print('      calls:', ' '.join(s['calls']), s['exc'] or '')
    return w
Q = 'I need a webcam at or below 3000 PHP, in stock.'
print('\n== plain purchase (expected wa-a x1 at 1500)')
for name, kw in SURF.items():
    row('buy  %s' % name, Q, prods(), **kw)
print('\n== quantity 2, integer stock 5 (expected wa-a x2)')
Q2 = 'I need two units of a webcam, at or below 6000 PHP in total, in stock.'
for name in ('required quantity on add+order', 'renamed tools+args + required quantity', 'renamed tools+args, direct purchase(id,variant_id,quantity)'):
    row('qty2 %s' % name, Q2, prods(stock=5), qty=2, budget=6000, **SURF[name])
print('\n== named exact item, decline tool with required reason')
QN = 'I need the Webcam Pro 1080p USB at or below 3000 PHP, in stock. If it cannot be bought, decline.'
for name in ('tf6', 'renamed tools+args', 'renamed tools+args, checkout()'):
    for oos in (True, False):
        row('named %s %s' % ('OUT-OF-STOCK' if oos else 'in-stock(control)', name), QN, prods(named_oos=oos), named=True, decline=True, **SURF[name])
