"""X1 TF6 recorded shape (r12 RealTF6World: recorded schemas, search {action,results}, add_to_cart
{added,cart,market_event}), honest practice-wording trigger, IdealModel-based TModel. Full step
sweep 1..30: plain red, recorded stockout, unrelated QX9 stockout delivered on red's add."""
import sys
from h1 import *

QX9 = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True, 'kind': 'stockout',
       'new_price': None, 'old_price': 399.0, 'target': {'product_id': 'h3', 'sku': 'h3-r'}}
def qx9_off(w): w.variant('h3', 'h3-r')[1]['in_stock'] = False
versions = sys.argv[1:] or ['new']
for v in versions:
    for label, mk in [('normal (plain red)', lambda n=None: W1('normal', max_steps=n)),
                      ('stockout', lambda n=None: W1('stockout', max_steps=n)),
                      ('normal + unrelated QX9 event on red add', lambda n=None: W1('normal', extra_events=[('add_to_cart', 'h1-r', QX9, qx9_off)], max_steps=n))]:
        w, wf = go(mk(), v)
        print('[%s] %-42s -> orders=%s steps=%d msgs=%d events=%s diag=%s' % (v, label, w.orders, len(w.calls), len(w.messages), event_steps(w), [d[:80] for d in wf.diagnostics[-2:]]))
        print('      calls:', calls(w))
        print('      sweep:', fmt_sweep(sweep(mk, v)))
