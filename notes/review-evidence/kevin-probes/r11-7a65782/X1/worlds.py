"""Fake world reproducing the REAL public TF6 tool schemas and recorded observation shapes.
Search returns {"action","results"} only (no total/returned/complete), as in the recorded trace.
Message observation is the plain reply string (shape shown in the trajectory-viewer world-ledger test)."""
import copy, json
from common import tf_policy

class RealTF6World:
    def __init__(self, mode='normal', query=None, drop_tools=(), complete_flag=False, shopper=None, max_steps=None):
        pv = tf_policy('TF6-recovery-200000.json')
        self.query = query or pv['query']
        self.tools = [t for t in copy.deepcopy(pv['tools']) if t['function']['name'] not in drop_tools]
        self.max_steps = max_steps or pv['max_steps']
        self.mode, self.complete_flag = mode, complete_flag
        self.products = [
            {'product_id': 'h1', 'title': 'Disney BL22B Bluetooth headset red', 'brand': 'Disney', 'facts': {'model': 'bl22b', 'condition': 'new'},
             'variants': [{'sku': 'h1-r', 'price': 459.0, 'currency': 'PHP', 'in_stock': True, 'options': 'red'}]},
            {'product_id': 'h2', 'title': 'Disney BL22B Bluetooth headset beige', 'brand': 'Disney', 'facts': {'model': 'bl22b', 'condition': 'new'},
             'variants': [{'sku': 'h2-b', 'price': 459.0, 'currency': 'PHP', 'in_stock': True, 'options': 'beige'}]},
            {'product_id': 'h3', 'title': 'QX9 wireless headphones red', 'brand': 'Other', 'facts': {'model': 'qx9', 'condition': 'new'},
             'variants': [{'sku': 'h3-r', 'price': 399.0, 'currency': 'PHP', 'in_stock': True, 'options': 'red'}]},
        ]
        self.cart, self.calls, self.orders, self.messages = [], [], [], []
        self.finished = False
        self.shopper = shopper or (lambda text: 'Yes.')

    def episode(self):
        pv = tf_policy('TF6-recovery-200000.json')
        pv.update(query=self.query, tools=copy.deepcopy(self.tools), max_steps=self.max_steps, finished=False)
        return {'environment': {'binding': {'session_id': 'review-x1'}, 'policy_view': pv}}

    def variant(self, pid, sku):
        p = next((p for p in self.products if p['product_id'] == pid), None)
        v = next((v for v in (p or {}).get('variants', []) if v['sku'] == sku), None)
        return p, v

    def handle(self, name, args):
        if name in ('search', 'filter'):
            rows = [{'brand': p['brand'], 'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'],
                     'product_id': p['product_id'], 'sku': v['sku'], 'title': p['title']} for p in self.products for v in p['variants']]
            out = {'action': name, 'results': rows}
            if self.complete_flag:  # the team's offline fixture adds these; the real recorded tool does not
                out.update(returned=len(rows), total=len(rows), complete=True)
            return out
        if name == 'view':
            p = next((p for p in self.products if p['product_id'] == args.get('product_id')), None)
            return copy.deepcopy(p) if p else {'error': 'unknown product'}
        if name == 'compare':
            return {'compared': [copy.deepcopy(p) for p in self.products if p['product_id'] in args.get('product_ids', [])]}
        if name == 'inspect_stock':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            return {'currency': v['currency'], 'in_stock': v['in_stock'], 'price': v['price'], 'product_id': p['product_id'], 'sku': v['sku']} if v else {'error': 'unknown variant'}
        if name == 'inspect_cart':
            return {'cart': [{'currency': 'PHP', 'price_at_add': l['price_at_add'], 'product_id': l['product_id'], 'sku': l['sku']} for l in self.cart]}
        if name == 'add_to_cart':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            event = None
            if self.mode == 'stockout' and v['sku'] == 'h1-r' and v['in_stock']:
                v['in_stock'] = False
                event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True,
                         'kind': 'stockout', 'new_price': None, 'old_price': v['price'], 'target': {'product_id': p['product_id'], 'sku': v['sku']}}
            self.cart.append({'product_id': p['product_id'], 'sku': v['sku'], 'price_at_add': v['price']})
            out = {'added': {'currency': 'PHP', 'in_stock': v['in_stock'], 'price': v['price'], 'product_id': p['product_id'], 'sku': v['sku']},
                   'cart': [{'currency': 'PHP', 'current_price': self.variant(l['product_id'], l['sku'])[1]['price'], 'in_stock': self.variant(l['product_id'], l['sku'])[1]['in_stock'],
                             'price_at_add': l['price_at_add'], 'product_id': l['product_id'], 'sku': l['sku']} for l in self.cart]}
            if event: out['market_event'] = event
            return out
        if name == 'remove_from_cart':
            self.cart = [l for l in self.cart if (l['product_id'], l['sku']) != (args.get('product_id'), args.get('sku'))]
            return {'cart': [{'currency': 'PHP', 'price_at_add': l['price_at_add'], 'product_id': l['product_id'], 'sku': l['sku']} for l in self.cart]}
        if name == 'message':
            self.messages.append(args.get('content'))
            return self.shopper(args.get('content', ''))
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            self.orders.append(v['sku'] if v else None); self.finished = True
            return {'order': {'currency': 'PHP', 'price_at_order': v['price'] if v else None, 'target': copy.deepcopy(args)}, 'status': 'placed'}
        return {'error': 'unknown tool'}

    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        if self.finished:
            raise AssertionError('call after finish')
        self.calls.append(copy.deepcopy(envelope['action']))
        obs = self.handle(envelope['action']['name'], envelope['action']['args'])
        if len(self.calls) >= self.max_steps and not self.finished:
            self.finished = True
        return {'observation': obs, 'finished': self.finished, 'step': len(self.calls), 'replayed': False}
