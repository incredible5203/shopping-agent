"""Fresh X1 freshness variants not in tests/test_mixed_r11_remediation.py.
Public TF6 tools/shapes; scripted IdealModel ('plain' encoding) + over-cap removal. Offline."""
import sys
from h import *

def make(kind):
    class W(RealTF6World):
        def handle(self, name, args):
            sku = args.get('sku')
            if kind == 'added_only_stockout' and name == 'add_to_cart' and sku == 'h1-r':
                self.variant('h1','h1-r')[1]['in_stock'] = False
                out = super().handle(name, args); return {'added': out['added']}
            if kind == 'added_only_price' and name == 'add_to_cart' and sku == 'h1-r':
                self.variant('h1','h1-r')[1]['price'] = 499.0
                out = super().handle(name, args); return {'added': out['added']}
            if kind == 'ok_only_stockout' and name == 'add_to_cart' and sku == 'h1-r':
                self.variant('h1','h1-r')[1]['in_stock'] = False
                super().handle(name, args); return {'status': 'added', 'cart_size': len(self.cart)}
            if kind == 'event_alt_fields' and name == 'add_to_cart' and sku == 'h1-r':
                # unfamiliar kind AND field names; cart rows carry only price_at_add (TF6 inspect_cart shape)
                self.variant('h1','h1-r')[1]['in_stock'] = False
                super().handle(name, args)
                return {'cart': [{'currency':'PHP','price_at_add':l['price_at_add'],'product_id':l['product_id'],'sku':l['sku']} for l in self.cart],
                        'event': {'type': 'inventory_update', 'product_id': 'h1', 'sku': 'h1-r', 'available': False}}
            if kind == 'event_partial_no_target' and name == 'add_to_cart' and sku == 'h1-r':
                self.variant('h1','h1-r')[1]['price'] = 499.0
                super().handle(name, args)
                return {'cart': [{'currency':'PHP','price_at_add':459.0,'product_id':l['product_id'],'sku':l['sku']} for l in self.cart],
                        'market_event': {'kind': 'repricing', 'old_price': 459.0, 'new_price': 499.0}}  # no currency, no target
            if kind == 'remove_event_other_sku':
                if name == 'add_to_cart' and sku == 'h1-r' and self.variant('h1','h1-r')[1]['in_stock']:
                    self.mode = 'stockout'; return super().handle(name, args)
                if name == 'remove_from_cart':
                    out = super().handle(name, args)
                    self.variant('h2','h2-b')[1]['price'] = 499.0
                    out['market_event'] = {'contract_version':'oro_event_v3','currency':'PHP','kind':'price_change','old_price':459.0,'new_price':499.0,
                                           'in_stock_before':True,'in_stock_after':True,'target':{'product_id':'h2','sku':'h2-b'}}
                    return out
                if name == 'add_to_cart' and sku == 'h2-b':
                    super().handle(name, args)
                    return {'cart': [{'currency':'PHP','price_at_add':459.0,'product_id':l['product_id'],'sku':l['sku']} for l in self.cart]}
            if kind == 'cart_read_only_change' and name == 'add_to_cart' and sku == 'h1-r':
                out = super().handle(name, args)
                self.variant('h1','h1-r')[1]['in_stock'] = False   # changes AFTER the add response
                return out
            return super().handle(name, args)
    return W

class ReadCartModel(Model):
    """Inspects the cart once after adding (with current fields) before ordering."""
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if (out.get('next') or {}).get('tool') == 'place_test_order' and not any(d.get('effect') == 'cart_read' for d in snap['sources'].values()):
            out['next'] = {'tool': 'inspect_cart', 'args': {}}
        return out

class CartRowsWorld(RealTF6World):
    pass

def run_kind(kind, version):
    W = make(kind)
    m = load(version); w = W('normal')
    mdl = Model(w, 'plain')
    if kind == 'cart_read_only_change':
        base = w.handle
        def handle(name, args):
            out = base(name, args)
            if name == 'inspect_cart':
                out = {'cart': [{'currency':'PHP','current_price':w.variant(l['product_id'],l['sku'])[1]['price'],'in_stock':w.variant(l['product_id'],l['sku'])[1]['in_stock'],
                                 'price_at_add':l['price_at_add'],'product_id':l['product_id'],'sku':l['sku']} for l in w.cart]}
            return out
        w.handle = handle
        mdl = ReadCartModel(w, 'plain')
    try:
        h, ev, px = run(m, w, mdl)
        exc = None
    except Exception as e:
        exc = '%s: %s' % (type(e).__name__, e)
    wf = m._captured[-1]
    stale = [o for o in w.orders if o and (not w.variant(o.split('-')[0], o)[1]['in_stock'] or w.variant(o.split('-')[0], o)[1]['price'] > 459)]
    trace(w, wf, '%s %s%s%s' % (version, kind, ' WRONG-ORDER' if stale else '', ' EXC ' + exc if exc else ''))

kinds = sys.argv[1:] or ['added_only_stockout','added_only_price','ok_only_stockout','event_alt_fields','event_partial_no_target','remove_event_other_sku','cart_read_only_change']
for k in kinds:
    for v in ('v12', 'v13'):
        run_kind(k, v)
