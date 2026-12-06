"""Public-shaped scripted worlds for X1 probes (TF6 schemas/observation shapes by default).

FlexWorld reproduces the recorded TF6 tool set (search/view/inspect_stock/inspect_cart/add_to_cart/
remove_from_cart/message/place_test_order) and observation shapes, search returning only
{action, results, returned} (top-k, no total/complete). Options rename tools/args, add a decline
tool with a required reason, a required quantity argument, a different message argument name,
a direct-buy purchase tool, integer stock, a product `category` fact, a question budget that the
store enforces (over-budget messages are refused), and hooks that change the world mid-episode.
"""
import copy, json
from x1common import tf_policy

CANON = ('search', 'view', 'inspect_stock', 'inspect_cart', 'add_to_cart', 'remove_from_cart', 'message', 'purchase', 'decline')

def headphones():
    """Kevin's TF6-like catalog: red BL22B (preferred), beige BL22B, cheaper QX9."""
    return [
        {'id': 'h1', 'title': 'Disney BL22B Bluetooth headset red', 'brand': 'Disney', 'facts': {'model': 'bl22b', 'condition': 'new'},
         'variants': [{'sku': 'h1-r', 'price': 459.0, 'currency': 'PHP', 'stock': True, 'options': 'red'}]},
        {'id': 'h2', 'title': 'Disney BL22B Bluetooth headset beige', 'brand': 'Disney', 'facts': {'model': 'bl22b', 'condition': 'new'},
         'variants': [{'sku': 'h2-b', 'price': 459.0, 'currency': 'PHP', 'stock': True, 'options': 'beige'}]},
        {'id': 'h3', 'title': 'QX9 wireless headphones red', 'brand': 'Other', 'facts': {'model': 'qx9', 'condition': 'new'},
         'variants': [{'sku': 'h3-r', 'price': 399.0, 'currency': 'PHP', 'stock': True, 'options': 'red'}]},
    ]

class FlexWorld:
    def __init__(self, query, products=None, *, names=None, id_name='product_id', sku_name='sku', msg_arg='content',
                 qty_arg=False, purchase_style='tf6', decline_tool=False, category=None, stock_mode='bool',
                 questions_limit=None, shopper=None, max_steps=30, hooks=(), descriptions=None, cart_item_field=False, search_arg='query'):
        self.search_arg = search_arg
        self.query = query
        self.products = copy.deepcopy(products if products is not None else headphones())
        self.names = {c: c for c in CANON}
        self.names['purchase'] = {'tf6': 'place_test_order', 'checkout': 'checkout', 'direct': 'purchase'}[purchase_style]
        self.names.update(names or {})
        self.actual = {v: k for k, v in self.names.items()}
        self.id_name, self.sku_name, self.msg_arg = id_name, sku_name, msg_arg
        self.qty_arg, self.purchase_style, self.decline_tool = qty_arg, purchase_style, decline_tool
        self.category, self.stock_mode = category, stock_mode
        self.questions_limit, self.max_steps = questions_limit, max_steps
        self.shopper = shopper or (lambda text, world: 'Yes.')
        self.hooks = list(hooks)
        self.cart_item_field = cart_item_field
        self.cart, self.calls, self.orders, self.messages, self.refused_messages, self.declines = [], [], [], [], 0, []
        self.finished = False
        self.state = {}
        self.tools = self._tools(descriptions or {})

    # ---------- tool schemas ----------
    def _tools(self, overrides):
        base = {t['function']['name']: copy.deepcopy(t) for t in tf_policy()['tools']}
        I, S = self.id_name, self.sku_name
        out = []
        def add(canon, desc, props, required):
            name = self.names[canon]
            out.append({'type': 'function', 'function': {'name': name, 'description': overrides.get(canon, desc),
                        'parameters': {'type': 'object', 'properties': props, 'required': required}}})
        add('search', base['search']['function']['description'], {self.search_arg: {'type': 'string'}, 'in_stock': {'type': 'boolean'}, 'k': {'type': 'integer'}}, [self.search_arg])
        add('view', base['view']['function']['description'], {I: {'type': 'string'}}, [I])
        add('inspect_stock', base['inspect_stock']['function']['description'], {I: {'type': 'string'}, S: {'type': 'string'}}, [I, S])
        if self.purchase_style != 'direct':
            add('inspect_cart', base['inspect_cart']['function']['description'], {}, [])
            props = {I: {'type': 'string'}, S: {'type': 'string'}}; req = [I, S]
            if self.qty_arg:
                props['quantity'] = {'type': 'integer', 'minimum': 1}; req = req + ['quantity']
            if self.cart_item_field:
                props['item'] = {'type': 'string'}; req = req + ['item']
            add('add_to_cart', 'Add a quantity of a specific variant to the cart.' if self.qty_arg else base['add_to_cart']['function']['description'], props, req)
            rprops = {I: {'type': 'string'}, S: {'type': 'string'}}
            add('remove_from_cart', base['remove_from_cart']['function']['description'], rprops, [I, S])
        add('message', base['message']['function']['description'], {self.msg_arg: {'type': 'string'}}, [self.msg_arg])
        if self.purchase_style == 'tf6':
            props = {I: {'type': 'string'}, S: {'type': 'string'}}; req = [I, S]
            if self.qty_arg:
                props['quantity'] = {'type': 'integer', 'minimum': 1}; req = req + ['quantity']
            add('purchase', 'Place the order for a variant in the cart. Ends the session.', props, req)
        elif self.purchase_style == 'checkout':
            add('purchase', 'Place the order for every line currently in the cart. Ends the session.', {}, [])
        else:
            props = {I: {'type': 'string'}, S: {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}}
            add('purchase', 'Purchase a specific variant directly, without a cart. Ends the session.', props, [I, S, 'quantity'])
        if self.decline_tool:
            add('decline', 'Decline the request when no available product satisfies it. Ends the session.', {'reason': {'type': 'string', 'minLength': 1}}, ['reason'])
        return out

    def episode(self):
        pv = tf_policy()
        pv.update(query=self.query, tools=copy.deepcopy(self.tools), max_steps=self.max_steps, finished=False)
        return {'environment': {'binding': {'session_id': 'anthony-x1'}, 'policy_view': pv}}

    # ---------- catalogue helpers ----------
    def variant(self, pid, sku):
        p = next((p for p in self.products if p['id'] == pid), None)
        v = next((v for v in (p or {}).get('variants', []) if v['sku'] == sku), None)
        return p, v

    def stock_value(self, v):
        if self.stock_mode == 'int':
            return v['stock'] if type(v['stock']) is int else (1 if v['stock'] else 0)
        return bool(v['stock']) if type(v['stock']) is not int else v['stock'] > 0

    def stock_field(self):
        return 'stock' if self.stock_mode == 'int' else 'in_stock'

    def row(self, p, v):
        return {'brand': p['brand'], 'currency': v['currency'], self.stock_field(): self.stock_value(v), 'price': v['price'],
                self.id_name: p['id'], self.sku_name: v['sku'], 'title': p['title']}

    def cart_rows(self, current=True):
        rows = []
        for l in self.cart:
            p, v = self.variant(l['id'], l['sku'])
            r = {'currency': v['currency'], 'price_at_add': l['price_at_add'], self.id_name: l['id'], self.sku_name: l['sku']}
            if current:
                r['current_price'] = v['price']; r[self.stock_field()] = self.stock_value(v)
            if self.qty_arg: r['quantity'] = l['quantity']
            if self.cart_item_field: r['item'] = l['item']
            rows.append(r)
        return rows

    # ---------- operations ----------
    def handle(self, op, args):
        I, S = self.id_name, self.sku_name
        if op == 'search':
            rows = [self.row(p, v) for p in self.products for v in p['variants']]
            if args.get('in_stock'):
                rows = [r for r in rows if r[self.stock_field()]]
            rows = rows[:10]
            return {'action': 'search', 'results': rows, 'returned': len(rows)}
        if op == 'view':
            p = next((p for p in self.products if p['id'] == args.get(I)), None)
            if not p: return {'error': 'unknown product'}
            out = {'brand': p['brand'], 'facts': copy.deepcopy(p['facts']), I: p['id'], 'title': p['title'],
                   'variants': [{'currency': v['currency'], self.stock_field(): self.stock_value(v), 'options': v['options'], 'price': v['price'], S: v['sku']} for v in p['variants']]}
            if self.category: out['category'] = p.get('category', self.category)
            return out
        if op == 'inspect_stock':
            p, v = self.variant(args.get(I), args.get(S))
            if not v: return {'error': 'unknown variant'}
            return {'currency': v['currency'], self.stock_field(): self.stock_value(v), 'price': v['price'], I: p['id'], S: v['sku']}
        if op == 'inspect_cart':
            return {'cart': self.cart_rows(current=False)}
        if op == 'add_to_cart':
            p, v = self.variant(args.get(I), args.get(S))
            if not v: return {'error': 'unknown variant'}
            q = args.get('quantity', 1)
            line = next((l for l in self.cart if (l['id'], l['sku']) == (p['id'], v['sku'])), None)
            if line: line['quantity'] += q
            else: self.cart.append({'id': p['id'], 'sku': v['sku'], 'price_at_add': v['price'], 'quantity': q, 'item': args.get('item')})
            added = {'currency': v['currency'], self.stock_field(): self.stock_value(v), 'price': v['price'], I: p['id'], S: v['sku']}
            return {'added': added, 'cart': self.cart_rows(current=True)}
        if op == 'remove_from_cart':
            self.cart = [l for l in self.cart if (l['id'], l['sku']) != (args.get(I), args.get(S))]
            return {'cart': self.cart_rows(current=False)}
        if op == 'message':
            text = args.get(self.msg_arg, '')
            if self.questions_limit is not None and len(self.messages) >= self.questions_limit:
                self.refused_messages += 1
                return {'error': 'question budget exhausted; message not delivered'}
            self.messages.append(text)
            return self.shopper(text, self)
        if op == 'purchase':
            if self.purchase_style == 'checkout':
                lines = copy.deepcopy(self.cart)
            elif self.purchase_style == 'direct':
                lines = [{'id': args.get(I), 'sku': args.get(S), 'quantity': args.get('quantity', 1)}]
            else:
                l = next((l for l in self.cart if (l['id'], l['sku']) == (args.get(I), args.get(S))), None)
                if l is None: return {'error': 'variant is not in the cart'}
                lines = [dict(l, quantity=args.get('quantity', l['quantity']))]
            placed = []
            for l in lines:
                p, v = self.variant(l['id'], l['sku'])
                placed.append({'sku': l['sku'], 'qty': l['quantity'], 'price': v['price'] if v else None,
                               'in_stock': (self.stock_value(v) if v else None)})
            self.orders.append(placed); self.finished = True
            return {'order': {'lines': placed, 'currency': 'PHP'}, 'status': 'placed'}
        if op == 'decline':
            self.declines.append(args.get('reason')); self.finished = True
            return {'status': 'declined'}
        return {'error': 'unknown tool'}

    def respond(self, envelope):
        assert envelope['step'] == len(self.calls) + 1, (envelope['step'], len(self.calls))
        if self.finished: raise AssertionError('call after finish')
        name, args = envelope['action']['name'], envelope['action']['args']
        self.calls.append(copy.deepcopy(envelope['action']))
        op = self.actual.get(name)
        obs = self.handle(op, args) if op else {'error': 'unknown tool'}
        for hook in self.hooks:
            obs = hook(self, op, args, obs)
        if len(self.calls) >= self.max_steps and not self.finished:
            self.finished = True
        return {'observation': obs, 'finished': self.finished, 'step': len(self.calls), 'replayed': False}

    # ---------- honest interface declarations for the scripted model ----------
    def interfaces(self):
        I, S, st = self.id_name, self.sku_name, self.stock_field()
        d = {t['function']['name']: t['function']['description'] for t in self.tools}
        n = self.names
        out = [
            {'tool': n['search'], 'effect': 'discover', 'quote': d[n['search']], 'item': '*',
             'read': {'rows': ['results'], 'id': [I], 'sku': [S], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': [st]}},
            {'tool': n['view'], 'effect': 'inspect', 'quote': d[n['view']], 'slots': {'id': [I]},
             'read': {'rows': [], 'id': [I], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': [S],
                      'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': [st], 'variant_currency': ['currency']}},
            {'tool': n['inspect_stock'], 'effect': 'offer', 'quote': d[n['inspect_stock']], 'slots': {'id': [I], 'sku': [S]},
             'read': {'rows': [], 'id': [I], 'sku': [S], 'price': ['price'], 'currency': ['currency'], 'stock': [st]}},
            {'tool': n['message'], 'effect': 'ask', 'quote': d[n['message']], 'slots': {'message': [self.msg_arg]}},
        ]
        if self.category:
            out[1]['read']['category'] = ['category']
        if self.purchase_style != 'direct':
            cart_read = {'cart_lines': ['cart'], 'id': [I], 'sku': [S]}
            if self.qty_arg: cart_read['quantity'] = ['quantity']
            if self.cart_item_field: cart_read['item'] = ['item']
            add_slots = {'id': [I], 'sku': [S]}
            if self.qty_arg: add_slots['quantity'] = ['quantity']
            if self.cart_item_field: add_slots['item'] = ['item']
            out += [
                {'tool': n['add_to_cart'], 'effect': 'cart_insert', 'quote': d[n['add_to_cart']], 'slots': add_slots, 'read': dict(cart_read)},
                {'tool': n['remove_from_cart'], 'effect': 'cart_remove', 'quote': d[n['remove_from_cart']], 'slots': {'id': [I], 'sku': [S]}, 'read': dict(cart_read)},
                {'tool': n['inspect_cart'], 'effect': 'cart_read', 'quote': d[n['inspect_cart']], 'read': dict(cart_read)},
            ]
        if self.purchase_style == 'tf6':
            slots = {'id': [I], 'sku': [S]}
            if self.qty_arg: slots['quantity'] = ['quantity']
            out.append({'tool': n['purchase'], 'effect': 'purchase', 'quote': 'Place the order for a variant in the cart.', 'slots': slots})
        elif self.purchase_style == 'checkout':
            out.append({'tool': n['purchase'], 'effect': 'purchase', 'quote': 'Place the order for every line currently in the cart.'})
        else:
            out.append({'tool': n['purchase'], 'effect': 'purchase', 'quote': 'Purchase a specific variant directly', 'slots': {'id': [I], 'sku': [S], 'quantity': ['quantity']}})
        if self.decline_tool:
            out.append({'tool': n['decline'], 'effect': 'decline', 'quote': 'Decline the request when no available product satisfies it.'})
        return out
