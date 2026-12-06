"""X0-N1 one-line control (team's strengthened witness): unrelated QX9 stockout delivered on red's add;
planner removes red (in stock) and orders beige alone. Original place_test_order (rejects 2-line carts). Delivery asserted."""
from h0 import *
class Unrel(LimWorld):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == 'h1-r':
            self.variant('h3', 'h3-r')[1]['in_stock'] = False
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h3', 'sku': 'h3-r'}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 399, 'new_price': None, 'currency': 'PHP'}
        return out
def rm_red(w):
    if any(c['name'] == 'add_to_cart' for c in w.calls) and any(l['sku'] == 'h1-r' for l in w.cart):
        return ('remove_from_cart', {'product_id': 'h1', 'sku': 'h1-r'})
def beige(w):
    if any(c['name'] == 'add_to_cart' for c in w.calls):
        p, v = w.variant('h2', 'h2-b'); return (p, v)
for v in ('v16', 'new'):
    for trig in (True, False):
        CAPS.clear()
        w, t, _ = quiet_run(Unrel('normal'), v, trigger=trig, pre_action=rm_red, select=beige)
        s = CAPS[-1]
        print('[%s] trigger=%-5s -> %s steps=%d events=%s red belief=%s truth red=%s calls=%s' % (v, trig, w.outcome, len(w.calls), event_steps(w), s.engine._field(('h1','h1-r'),'@stock')[0], w.variant('h1','h1-r')[1]['in_stock'], calls(w)[7:]))
