"""X0 TF6 recorded shape (3-product RecordedTF6World, search reduced to {action,results}), honest
practice-wording trigger. Full step-limit sweep 1..30 for: plain red purchase, recorded stockout,
and an unrelated QX9 stockout delivered on red's add (delivery asserted)."""
import sys
from h0 import *

class Unrel(LimWorld):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == 'h1-r':
            self.variant('h3', 'h3-r')[1]['in_stock'] = False
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h3', 'sku': 'h3-r'},
                                   'in_stock_before': True, 'in_stock_after': False, 'old_price': 399, 'new_price': None, 'currency': 'PHP'}
        return out

versions = sys.argv[1:] or ['new']
for v in versions:
    for ask_all in (True, False):
        for label, mk in [('normal (plain red)', lambda: LimWorld('normal')), ('stockout', lambda: LimWorld('stockout')),
                          ('normal + unrelated QX9 event on red add', lambda: Unrel('normal'))]:
            # unlimited (30) detailed run
            CAPS.clear()
            w, tele, _ = quiet_run(mk(), v, ask_all=ask_all)
            s = CAPS[-1]
            stock = {k: s.engine._field(k, '@stock')[0] for k in [('h1', 'h1-r'), ('h2', 'h2-b'), ('h3', 'h3-r')]}
            print('[%s ask_all=%s] %-42s -> %s steps=%d events=%s' % (v, ask_all, label, w.outcome, len(w.calls), event_steps(w)))
            print('      calls:', calls(w))
            print('      X0 stock belief:', stock, 'stockout_evidence:', dict(getattr(s, 'stockout_evidence', {})))
            print('      sweep:', fmt_sweep(sweep(mk, v, ask_all=ask_all)))
