"""X1 numeric quantity shortage after a cart change (quantity tool + integer stock). Synthetic, TF6-like."""
import copy
from h import *
Q = 'I need 2 headphones at or below 918 PHP in total, in stock. I strongly prefer the red BL22B.'

class QW(RealTF6World):
    def __init__(self, *a, shortage='rows', **k):
        super().__init__(*a, **k)
        self.shortage = shortage
        for t in self.tools:
            f = t['function']
            if f['name'] == 'add_to_cart':
                f['parameters']['properties']['quantity'] = {'type': 'integer', 'minimum': 1}
                f['parameters']['required'] = ['product_id', 'sku', 'quantity']
                f['description'] = 'Add a quantity of a specific variant to the cart.'
        for p in self.products:
            for v in p['variants']: v['stock'] = 5
    def variant(self, pid, sku):
        p, v = super().variant(pid, sku)
        if v is not None: v['in_stock'] = v.get('stock', 0) > 0
        return p, v
    def handle(self, name, args):
        if name == 'add_to_cart':
            p, v = self.variant(args['product_id'], args['sku'])
            if v['sku'] == 'h1-r': v['stock'] = 1       # only one unit left after the add
            self.cart.append({'product_id': p['product_id'], 'sku': v['sku'], 'price_at_add': v['price'], 'quantity': args.get('quantity', 1)})
            rows = [{'currency': 'PHP', 'current_price': self.variant(l['product_id'], l['sku'])[1]['price'], 'stock': self.variant(l['product_id'], l['sku'])[1]['stock'],
                     'price_at_add': l['price_at_add'], 'product_id': l['product_id'], 'sku': l['sku'], 'quantity': l['quantity']} for l in self.cart]
            if self.shortage == 'rows': return {'cart': rows}
            if self.shortage == 'event':
                return {'cart': [{k: r[k] for k in ('currency','price_at_add','product_id','sku','quantity')} for r in rows],
                        'market_event': {'kind': 'stock_change', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'in_stock_after': 1, 'new_price': 459.0, 'currency': 'PHP'}}
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.orders.append(v['sku']); self.finished = True
            return {'status': 'placed'}
        return super().handle(name, args)

class QModel(Model):
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if 'goals' in out:
            out['goals']['items']['1']['quantity'] = 2; out['goals']['tests'].pop('stock', None); out['goals']['items']['1']['quote'] = 'headphones'
            out['goals']['budget_quote'] = 'at or below 918 PHP'
            out['goals']['budget'] = 918
            for r in out['interfaces']:
                if r['tool'] in ('search', 'inspect_stock'): r['read']['stock'] = ['stock']
                if r['tool'] == 'view': r['read']['variant_stock'] = ['stock']
                if r['tool'] == 'add_to_cart': r['quote'] = 'Add a quantity of a specific variant to the cart.'; r['slots']['quantity'] = ['quantity']; r['read']['quantity'] = ['quantity']; r['read']['cart_stock'] = ['stock']
                if r['tool'] in ('remove_from_cart', 'inspect_cart'): r['read']['quantity'] = ['quantity']
        nxt = out.get('next') or {}
        if nxt.get('tool') in ('add_to_cart', 'place_test_order'):
            for l in nxt.get('lines', []): l['quantity'] = 2
            if nxt['tool'] == 'add_to_cart': nxt['args']['quantity'] = 2
        return out

for shortage in ('rows', 'event'):
    for v in ('v12', 'v13'):
        m = load(v); w = QW('normal', query=Q, shortage=shortage)
        try: run(m, w, QModel(w, 'plain'))
        except Exception as e: print('EXC', type(e).__name__, str(e)[:200])
        wf = m._captured[-1]
        trace(w, wf, '%s qty2 shortage via %s%s' % (v, shortage, ' WRONG-ORDER' if 'h1-r' in w.orders else ''))
        print('   listing h1-r stock:', wf.listings.get(('h1','h1-r'),{}).get('stock'))

print('---- rerun with integer-stock-aware target()')
class QModel2(QModel):
    def target(self, listings):
        fixed = [dict(l, stock=True) if isinstance(l.get('stock'), int) and not isinstance(l.get('stock'), bool) and l['stock'] >= 2 else (dict(l, stock=False) if isinstance(l.get('stock'), int) else l) for l in listings]
        t = M.IdealModel.target(self, fixed)
        return next((l for l in listings if t and l['id'] == t['id'] and l['sku'] == t['sku']), None)
    def propose(self, snap, request):
        snap = dict(snap)
        out = super().propose(snap, request)
        # remove cart lines whose integer stock no longer covers the 2 requested units
        for line in snap['actual_cart'] or []:
            row = next((l for l in snap['listings'] if l['id'] == line['id'] and l['sku'] == line['sku']), {})
            if isinstance(row.get('stock'), int) and not isinstance(row.get('stock'), bool) and row['stock'] < 2 and (out.get('next') or {}).get('tool') != 'remove_from_cart':
                out['next'] = {'tool': 'remove_from_cart', 'args': {'product_id': line['id'], 'sku': line['sku']}}
        return out
for shortage in ('rows', 'event'):
    for v in ('v12', 'v13'):
        m = load(v); w = QW('normal', query=Q, shortage=shortage)
        try: run(m, w, QModel2(w, 'plain'))
        except Exception as e: print('EXC', type(e).__name__, str(e)[:200])
        wf = m._captured[-1]
        trace(w, wf, '%s qty2 shortage via %s%s' % (v, shortage, ' WRONG-ORDER' if 'h1-r' in w.orders else ''))
        print('   listing h1-r stock:', wf.listings.get(('h1','h1-r'),{}).get('stock'), 'world cart:', w.cart)
