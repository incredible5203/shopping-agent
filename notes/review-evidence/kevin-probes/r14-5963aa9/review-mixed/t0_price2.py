"""X0 price rise follow-up: regex-matching label 'price changed', and a planner that inspects stock after add."""
import sys
from t0_price import PriceWorld, keep_red
from h0 import *
for v in ('new',):
    for label in ('price changed', 'price_change'):
        CAPS.clear()
        w, tele, _ = quiet_run(PriceWorld(label), v, select=keep_red)
        print('[%s] label=%-14s insist-red -> %s calls=%s' % (v, label, w.outcome, calls(w)[7:]))
    def inspect_after_add(w):
        adds = [i for i, c in enumerate(w.calls) if c['name'] == 'add_to_cart']
        if adds and not any(c['name'] == 'inspect_stock' for c in w.calls[adds[0]:]):
            return ('inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'})
    CAPS.clear()
    w, tele, _ = quiet_run(PriceWorld('price_change'), v, select=keep_red, pre_action=inspect_after_add)
    print('[%s] price_change, planner inspects red after add, insist-red -> %s calls=%s' % (v, w.outcome, calls(w)[7:]))
