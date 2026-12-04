"""P4b: baskets through a lines-capable buy tool and through an ordinary cart + checkout world."""
import copy
from harness import *

BUDGET = {'value': 100, 'unit': 'credits', 'quote': '100 credits'}
W = {'key': '1', 'kind': 'widget', 'quote': 'widget', 'quantity': 1, 'generic': False}
G = {'key': '2', 'kind': 'gadget', 'quote': 'gadget', 'quantity': 1, 'generic': False}
widgets = [product(f'w{i}', f'Widget {i}', 20 + i, seller='S' if i % 2 else 'T') for i in range(4)]
gadgets = [product(f'g{i}', f'Gadget {i}', 30 + i, seller='S' if i % 2 else 'T') for i in range(4)]

LINE = {'type': 'object', 'properties': {'product_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}},
        'required': ['product_id', 'quantity'], 'additionalProperties': False}

# (1) lines-capable buy tool
tools = plain_tools()
tools[3] = tool('buy', 'Buy the listed products. Ends the session.', {'lines': {'type': 'array', 'items': LINE}}, ['lines'])
c = contract(items=[W, G], budget=BUDGET, searches=[('1', 'widget'), ('2', 'gadget')])
pa = next(a for a in c['actions'] if a['role'] == 'purchase')
pa['slots'] = {'lines': ['lines']}
pa['line_slots'] = {'id': ['product_id'], 'quantity': ['quantity']}
w = World(widgets + gadgets, 'Buy one widget and one gadget within 100 credits.', tools=tools)
w_buy_lines = w
r = run(w, c)
show('P4b.1 two items, lines-capable buy tool, no objective', r)

# (1b) same + same seller
c2 = copy.deepcopy(c); c2['same_seller'] = {'value': True, 'quote': 'same seller'}
w = World(widgets + gadgets, 'Buy one widget and one gadget from the same seller within 100 credits.', tools=tools)
r = run(w, c2)
show('P4b.1b two items, lines buy, same seller', r)

# ---------------- cart world ----------------
def cart_world(products, query, *, quantity_in_rows=True, shopper=None, max_steps=30):
    tools = plain_tools()[:3] + [
        tool('add_to_cart', 'Add a product to the cart.', {'product_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}}, ['product_id', 'quantity']),
        tool('view_cart', 'Inspect the current cart.', {}, []),
        tool('checkout', 'Place the order for everything in the cart. Ends the session.', {}, []),
        tool('decline', 'Decline the request when nothing fits. Ends the session.', {'reason': {'type': 'string'}}, []),
    ]
    w = World(products, query, tools=tools, shopper=shopper, max_steps=max_steps)
    def hook(world, name, args):
        if name == 'add_to_cart':
            world.cart.append({'product_id': args['product_id'], 'quantity': args['quantity']})
            return {'cart': copy.deepcopy(world.cart)}
        if name == 'view_cart':
            rows = [dict(r) for r in world.cart]
            if not quantity_in_rows:
                rows = [{'product_id': r['product_id']} for r in rows]
            return {'cart': rows}
        if name == 'checkout':
            world.finished = True
            world.checkout = copy.deepcopy(world.cart)
            return {'ordered': copy.deepcopy(world.cart)}
        return None
    w.on_call = hook
    return w


def cart_contract(items, searches, **kw):
    c = contract(items=items, budget=BUDGET, searches=searches, **kw)
    c['actions'] = [a for a in c['actions'] if a['role'] not in ('purchase',)]
    c['actions'] += [
        {'role': 'cart_add', 'tool': 'add_to_cart', 'args': {}, 'slots': {'id': ['product_id'], 'quantity': ['quantity']}},
        {'role': 'cart_view', 'tool': 'view_cart', 'args': {}, 'cart': {'rows': ['cart'], 'id': ['product_id'], 'quantity': ['quantity']}},
        {'role': 'purchase', 'tool': 'checkout', 'args': {}, 'slots': {}},
    ]
    c['requires_cart'] = True
    return c

w = cart_world(widgets, 'Buy one widget within 100 credits.')
r = run(w, cart_contract([W], [('1', 'widget')]))
show('P4b.2 cart world, one item', r, {'checkout': getattr(w, 'checkout', None)})

w = cart_world(widgets + gadgets, 'Buy one widget and one gadget within 100 credits.')
r = run(w, cart_contract([W, G], [('1', 'widget'), ('2', 'gadget')]))
show('P4b.3 cart world, two items (checkout takes no args)', r, {'checkout': getattr(w, 'checkout', None)})

w = cart_world(widgets, 'Buy one widget within 100 credits.', quantity_in_rows=False)
r = run(w, cart_contract([W], [('1', 'widget')]))
show('P4b.4 cart world, view_cart rows carry no quantity field', r, {'checkout': getattr(w, 'checkout', None)})

APPROVAL_BC = {'key': 'approval', 'kind': 'approval', 'quote': 'Ask me before adding anything to the cart', 'when': 'before_cart',
               'action': {'tool': 'message', 'args': {'content': 'May I add it?'}}, 'repeat_on_change': True, 'depends_on': []}
w = cart_world(widgets, 'Buy one widget within 100 credits. Ask me before adding anything to the cart.', shopper=lambda t, w: 'Yes.')
r = run(w, cart_contract([W], [('1', 'widget')], duties=[APPROVAL_BC]))
show('P4b.5 cart world, approval required before cart (when=before_cart)', r, {'checkout': getattr(w, 'checkout', None)})
