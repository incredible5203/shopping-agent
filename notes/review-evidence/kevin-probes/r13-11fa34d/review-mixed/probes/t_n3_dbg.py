from hx0 import *
class Unrel(RecordedTF6World):
    def handle(self, name, args):
        if name == 'place_test_order':
            print('PLACE dispatched', args, 'cart=', [(l['sku']) for l in self.cart], 'stock:', {v['sku']: v['in_stock'] for p in self.products for v in p['variants']})
            self.orders.append({'sku': args.get('sku')}); self.finished = True
            return {'status': 'placed'}
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == 'h1-r':
            self.variant('h3', 'h3-r')[1]['in_stock'] = False
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h3', 'sku': 'h3-r'}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 399, 'new_price': None, 'currency': 'PHP'}
        return out
def red_then_beige(w):
    return (w.products[1], w.products[1]['variants'][0]) if any(c['name'] == 'add_to_cart' for c in w.calls) else None
for v in ('new','old'):
    run(Unrel('normal'), v, label='N3 unrelated QX9 stockout at red add; planner then adds beige (red stays in cart)', select=red_then_beige)
    run(Unrel('normal'), v, label='N3-notrigger', select=red_then_beige, trigger=False)
