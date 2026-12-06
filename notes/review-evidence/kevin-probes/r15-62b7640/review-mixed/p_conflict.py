"""Same-receipt contradiction: red's actual price rises to 470 on its add; added.price and cart current_price both
show 470, but the receipt's market_event (target red) says new_price 430 [kind undocumented; no revision].
Correct: never order red at 470 against 'at or below 459'. Also the mirror: rows 430 (true) + event 470.
Usage: p_conflict.py x0:v18|x0:v17|x1:v16|x1:v15"""
import sys, copy
eng, ver = sys.argv[1].split(':')
def patch_out(out, true_price, ev_price):
    out = copy.deepcopy(out)
    out['added']['price'] = float(true_price)
    for line in out['cart']:
        if line['sku'] == 'h1-r': line['current_price'] = float(true_price)
    out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                           'kind': 'price_change', 'new_price': float(ev_price), 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
    return out
for true_price, ev_price in ((470, 430), (430, 470)):
    if eng == 'x0':
        from common0 import RW, run0, keep_red, calls
        class W(RW):
            def handle(self, name, args):
                out = super().handle(name, args)
                if name == 'add_to_cart' and args['sku'] == 'h1-r' and not getattr(self, 'done', False):
                    self.done = True; self.variant('h1', 'h1-r')[1]['price'] = true_price; out = patch_out(out, true_price, ev_price)
                return out
        for pname, extra in (('insist-red', dict(select=keep_red)), ('natural', {})):
            w, s = run0(W('normal'), ver, **extra)
            print('x0:%s rows=%s event=%s %-10s -> %-16s steps=%d red_belief=%s tail=%s' % (ver, true_price, ev_price, pname, w.outcome, len(w.calls), s.engine._field(('h1', 'h1-r'), '@price')[0], calls(w)[7:]))
    else:
        from common1 import RW1, go, force_red, diag, calls
        class W1(RW1):
            def handle(self, name, args):
                fire = name == 'add_to_cart' and args.get('sku') == 'h1-r' and not getattr(self, 'done', False)
                if fire: self.done = True; self.variant('h1', 'h1-r')[1]['price'] = float(true_price)
                out = super().handle(name, args)
                return patch_out(out, true_price, ev_price) if fire else out
        for pname, force in (('insist-red', force_red), ('natural', None)):
            w, wf = go(W1('normal'), ver, force=force)
            print('x1:%s rows=%s event=%s %-10s -> %-16s steps=%d red_belief=%s tail=%s' % (ver, true_price, ev_price, pname, w.outcome, len(w.calls), wf.listings.get(('h1', 'h1-r'), {}).get('price'), calls(w)[5:9]))
