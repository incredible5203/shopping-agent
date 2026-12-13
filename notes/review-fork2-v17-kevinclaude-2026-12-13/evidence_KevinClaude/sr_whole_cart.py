"""SR (v17) in a whole-cart world: the cart tool takes the whole basket in one call, as race 51-52's HoldToBasket,
hold_item, setToCart and HoldSelection do. Offline, no model, no network: it reuses checks/finish.py's in-process
store and stub client, as analysis/v17-build/sr_fixtures.py does, with the cart tool swapped for a whole-cart one.

Cases (the store keeps a line added while sold out, as sr_fixtures.py's stock_out_on_add does):
  W-B6: swap_line on a two-item cart when the new listing goes sold out on addition;
  W-SILENT: silent_hold's failed-swap path, with an add refusal and with a sold-out-on-add reply.
Usage: python3 -I -B sr_whole_cart.py AGENT_PATH
"""
import copy
import runpy
import sys

sys.dont_write_bytecode = True
LIB = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/checks/finish.py', run_name='lib')
G = LIB['episode'].__globals__
G['TOOLS'] = [t for t in G['TOOLS'] if t[0] != 'cart_set'] + [
    ('cart_put', {'lines': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'item_id': {'type': 'string'}, 'quantity': {'type': 'integer', 'minimum': 1}}, 'required': ['item_id', 'quantity']}}}, ['lines'])]
G['ROLES'] = dict(G['ROLES'], cart='cart_put')
L = LIB['listing']
m, client = LIB['load'](sys.argv[1])
tag = sys.argv[1].rsplit('/', 1)[-1]


class Shop(LIB['Store']):
    def __init__(self, listings, add_fail=(), stock_out_on_add=()):
        super().__init__(listings)
        self.add_fail, self.soa, self.log = set(add_fail), set(stock_out_on_add), []

    def respond(self, body):
        a = body.get('action') or {}
        name, args = a.get('name'), a.get('args') or {}
        self.log.append((name, [(x.get('item_id'), x.get('quantity')) for x in args.get('lines') or []]))
        if name != 'cart_put':
            return super().respond(body)
        self.step += 1
        new = {x['item_id']: int(x.get('quantity', 1)) for x in args.get('lines') or []}
        if any(i in self.add_fail and i not in self.cart for i in new):
            return {'observation': {'error': 'Out of stock: this item cannot be added to the cart.'}, 'finished': False, 'step': self.step}
        added = [i for i in new if i not in self.cart and i in self.soa]
        self.cart = new
        for i in added:
            self.listings[i]['in_stock'] = False
        cart = [{'item_id': k, 'quantity': q, 'price': self.listings[k]['price'], 'in_stock': self.listings[k].get('in_stock', True)} for k, q in self.cart.items()]
        obs = {'cart': cart}
        if added:
            obs.update(added={'item_id': added[0], 'in_stock': False},
                       market_event={'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'target': {'item_id': added[0]}})
        return {'observation': obs, 'finished': False, 'step': self.step}


def ep_for(listings, items, cart, pick='cheapest', steps=40, **kw):
    ep, st = LIB['episode'](m, client, copy.deepcopy(listings), items, budget=5000, pick=pick, steps=steps)
    shop = Shop(st.listings, **kw)
    client.handler = shop.respond
    shop.cart = dict(cart)
    ep.set_cart(dict(cart), 0)
    return ep, shop


held = lambda shop: sorted(i for i, q in shop.cart.items() if q > 0)
two = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
lst = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
       L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
ep, shop = ep_for(lst, two, [('p-a', 1), ('p-h', 1)], stock_out_on_add=['p-c'])
print(tag, 'cart role', ep.roles.get('cart'), '| cart_calls form', ep.cart_calls({'p-a': 1, 'p-h': 1}, []))
moved = ep.swap_line('p-a', 'p-c', 1, ep.tail())
print(tag, 'W-B6 moved', moved, '| store cart', held(shop), '| refused', sorted(ep.proven_refused), '| agent cart_ids', ep.cart_ids(), '| calls', shop.log)
silent = [L('p-a', 'Cardigans', 1500, {'material': 'wool', 'fit': 'regular'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
for pick in ('any', 'cheapest'):
    for fail in ('add_fail', 'stock_out_on_add'):
        ep, shop = ep_for(silent, [('cardigan', 'Cardigans', 1, ['color: blue'])], [('p-a', 1)], pick=pick, **{fail: ['p-c']})
        said = ep.silent_hold()
        kinds = [(e.get('kind'), e.get('moved'), e.get('best')) for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('silent_search', 'swap_refused')]
        print(tag, f'W-SILENT pick={pick} fail={fail} | said {said[:110]!r} | trace {kinds} | refused {sorted(ep.proven_refused)} '
              f'| store cart {held(shop)} | in stock {[i for i in held(shop) if shop.listings[i].get("in_stock", True)]} | calls {shop.log}')
