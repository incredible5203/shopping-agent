"""X0: price rise delivered on red's add (recorded add_to_cart shape: added reflects post-event state,
cart line price_at_add=459 current_price=470), budget 'at or below 459 PHP'. Planner insists on red
(or natural tiers). Order charges the current price. Several event labels plus a silent change."""
import sys, copy
from h0 import *

class PriceWorld(LimWorld):
    def __init__(self, label, new=470, trigger_sku='h1-r'):
        super().__init__('normal'); self.label, self.new, self.trigger_sku, self.done = label, new, trigger_sku, False
    def handle(self, name, args):
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.orders.append({'sku': args.get('sku'), 'price': v['price']}); self.finished = True
            return {'status': 'placed', 'order': {'currency': 'PHP', 'price_at_order': v['price'], 'target': copy.deepcopy(args)}}
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == self.trigger_sku and not self.done:
            self.done = True
            p, v = self.variant('h1', 'h1-r'); old = v['price']; v['price'] = self.new
            out = copy.deepcopy(out); out['added']['price'] = self.new
            for line in out['cart']:
                if line['sku'] == 'h1-r': line['current_price'] = self.new
            if self.label:
                out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                                       'kind': self.label, 'new_price': float(self.new), 'old_price': float(old), 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
        return out
    @property
    def outcome(self):
        return ('BUY %s@%s' % (self.orders[-1]['sku'], self.orders[-1]['price'])) if self.orders else 'UNFINISHED'

def keep_red(w):
    p, v = w.variant('h1', 'h1-r'); return (p, v)
V = sys.argv[1:] or ['new']
for v in V:
    for label in ('price_change', 'price_increase', 'price_spike', 'repriced', None):
        for sel_name, sel in (('insist-red', keep_red), ('natural', None)):
            CAPS.clear()
            w, tele, _ = quiet_run(PriceWorld(label), v, select=sel)
            s = CAPS[-1]
            pr = s.engine._field(('h1', 'h1-r'), '@price')[0] if hasattr(s.engine, '_field') else None
            print('[%s] label=%-15s planner=%-10s -> %-16s steps=%d X0 red price belief=%s calls=%s' % (v, label, sel_name, w.outcome, len(w.calls), pr, calls(w)[7:]))
