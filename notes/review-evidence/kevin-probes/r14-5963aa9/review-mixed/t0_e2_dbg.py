import sys, io, contextlib
sys.argv=['x','new']
buf=io.StringIO()
with contextlib.redirect_stdout(buf):
    import t0_events_fair as F
from h0 import *
e = F.T.ev(kind='stockout', old_price=459)
hx0.run(F.T.EW(event=e), 'new', verbose=True, label='E2 refresh', pre_action=F.refresh)
e = dict(F.T.ev(kind='stockout', target={'product_id': 'h1', 'sku': 'h1-r'}, old_price=459), id='evt-0017')
hx0.run(F.T.EW(event=e, effect=F.T.off('h1','h1-r')), 'new', verbose=True, label='E5b refresh', pre_action=F.refresh)
