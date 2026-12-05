"""X1 on the public TF6 shape: search {action,results} only. (a) plain red purchase, (b) recorded stockout,
with the faithful 'fallback' encoding (tiers red+model > model > any) and the 'plain' encoding (model hard).
Also the recorded gated shopper: message result carries an empty reply (recorded user_sim content "")."""
from h import *
for enc in ('fallback', 'plain'):
    for mode in ('normal', 'stockout'):
        for shopper_label, shopper in (('Yes.', None), ('empty reply ""', lambda t: ''), ('ack {"sent":true}', lambda t: {'sent': True})):
            m = load('v13'); w = RealTF6World(mode, shopper=shopper)
            run(m, w, Model(w, enc))
            wf = m._captured[-1]
            extra = ''
            if mode == 'stockout' and not w.orders:
                extra = ' feasible(h2-b)=%s inventory_complete=%s' % (wf.feasible([{'id':'h2','sku':'h2-b','quantity':1,'item':'1'}]), wf.inventory_complete('1'))
            print('enc=%-8s mode=%-8s shopper=%-18s -> orders=%s steps=%d msgs=%d diag=%s%s' % (enc, mode, shopper_label, w.orders, len(w.calls), len(w.messages), wf.diagnostics[-2:], extra))
