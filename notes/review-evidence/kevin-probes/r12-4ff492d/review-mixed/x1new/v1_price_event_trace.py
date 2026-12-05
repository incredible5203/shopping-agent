"""Trace s6 price-event (Kevin probe) with full calls/messages, plus realistic shopper."""
from h import *
class PriceWorld(RealTF6World):
    def handle(self, name, args):
        if name == 'add_to_cart' and args.get('sku') == 'h1-r' and self.variant('h1', 'h1-r')[1]['price'] == 459.0:
            v = self.variant('h1', 'h1-r')[1]; v['price'] = 499.0
            out = super().handle(name, args)
            out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
                                   'kind': 'price_change', 'new_price': 499.0, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
            return out
        return super().handle(name, args)
for variant in ('plain','fallback'):
    m = load(); w = PriceWorld('normal')
    h, ev, px = run(m, w, M.IdealModel(w, variant))
    wf = m._captured[-1]
    print('== variant', variant); trace(w, wf)
    print('  listing h1-r', {k:wf.listings[('h1','h1-r')].get(k) for k in ('price','stock','step')}, 'floors', wf.cart_offer_floors, 'cart', wf.actual_cart)
