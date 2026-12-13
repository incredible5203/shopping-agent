# SR fixtures for v17: copied from Wesley's v16 review (notes/review-fork2-v16-wesley-2026-12-13/evidence_v16/
# d1-code-verify/scripts/swap_fixtures.py), unchanged apart from this header. Offline, no model, no network.
# Usage: python3 -I -B sr_fixtures.py AGENT_PATH
import sys
sys.dont_write_bytecode = True
import runpy, json
LIB = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/checks/finish.py', run_name='lib')
L = LIB['listing']
m, client = LIB['load'](sys.argv[1])
tag = sys.argv[1].rsplit('/', 1)[-1]

class Shop(LIB['Store']):
    def __init__(self, listings, add_fail=(), stock_out_on_add=()):
        super().__init__(listings); self.add_fail, self.soa, self.log = set(add_fail), set(stock_out_on_add), []
    def respond(self, body):
        a = body.get('action') or {}; name, args = a.get('name'), a.get('args') or {}
        self.log.append((name, dict(args)))
        if name == 'cart_set' and args.get('item_id') in self.add_fail and int(args.get('quantity', 1)) > 0:
            self.step += 1
            return {'observation': {'error': 'Out of stock: this item cannot be added to the cart.'}, 'finished': False, 'step': self.step}
        if name == 'cart_set' and args.get('item_id') in self.soa and int(args.get('quantity', 1)) > 0:
            self.step += 1; i = args['item_id']; self.cart[i] = int(args.get('quantity', 1)); self.listings[i]['in_stock'] = False
            cart = [{'item_id': k, 'quantity': q, 'price': self.listings[k]['price'], 'in_stock': self.listings[k].get('in_stock', True)} for k, q in self.cart.items() if q > 0]
            return {'observation': {'added': {'item_id': i, 'in_stock': False}, 'cart': cart,
                                    'market_event': {'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'target': {'item_id': i}}}, 'finished': False, 'step': self.step}
        return super().respond(body)

import copy
def ep_for(listings, items, cart, pick='cheapest', steps=40, **kw):
    listings = copy.deepcopy(listings)
    ep, st = LIB['episode'](m, client, listings, items, budget=5000, pick=pick, steps=steps)
    shop = Shop(st.listings, **kw); client.handler = shop.respond
    ep.set_cart(dict(cart), 0)
    return ep, shop

def held(shop): return sorted(i for i, q in shop.cart.items() if q > 0)
def calls(shop): return [(n, a.get('item_id'), a.get('quantity')) for n, a in shop.log]

cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-b', 'Cardigans', 1200, {'color': 'red', 'material': 'wool'}),
         L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
# C5 retargeted
ep, shop = ep_for(cards, [('cardigan', 'Cardigans', 1, ['color: blue']), ('cardigan', 'Cardigans', 1, ['color: red'])], [('p-a', 1), ('p-b', 1)])
own = ep.line_items(); pool = ep.proven_candidates(1, ep.others_cost(ep.cart_ids(), 'p-a'))
moved = ep.swap_line('p-a', 'p-c', 1, ep.tail())
print(tag, 'C5 line_items', own, '| proven(1)', pool, '| moved', moved, '| store cart', held(shop), '| ok', moved and held(shop) == ['p-b', 'p-c'])
# C6 retargeted
lst = [cards[0], cards[2], L('p-h', 'Hoodies', 900, {'color': 'black'})]
two = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
ep, shop = ep_for(lst, two, [('p-a', 1), ('p-h', 1)], add_fail=['p-c'])
moved = ep.swap_line('p-a', 'p-c', 1, ep.tail())
print(tag, 'C6 moved', moved, '| store cart', held(shop), '| refused', sorted(ep.proven_refused), '| calls', calls(shop), '| ok', (not moved) and held(shop) == ['p-a', 'p-h'] and 'p-c' in ep.proven_refused)
# B6 retargeted (sold out on addition)
lst = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}), L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
ep, shop = ep_for(lst, two, [('p-a', 1), ('p-h', 1)], stock_out_on_add=['p-c'])
moved = ep.swap_line('p-a', 'p-c', 1, ep.tail())
print(tag, 'B6 moved', moved, '| store cart', held(shop), '| refused', sorted(ep.proven_refused), '| agent cart_ids', ep.cart_ids(), '| calls', calls(shop))
# silent_hold failed-swap path (D1C-10), any pick and cheapest pick; v15 runs pick_swap() first as its buy_holds does
silent = [L('p-a', 'Cardigans', 1500, {'material': 'wool', 'fit': 'regular'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
for pick in ('any', 'cheapest'):
    for fail in ('add_fail', 'stock_out_on_add', None):
        kw = {fail: ['p-c']} if fail else {}
        ep, shop = ep_for(silent, [('cardigan', 'Cardigans', 1, ['color: blue'])], [('p-a', 1)], pick=pick, **kw)
        first = ep.pick_swap() if hasattr(ep, 'pick_swap') else None
        said = first or ep.silent_hold()
        kinds = [(e.get('kind'), e.get('moved'), e.get('best')) for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('pick_swap', 'silent_search', 'swap_refused')]
        print(tag, f'SILENT pick={pick} fail={fail} | pick_swap->{(first or "")[:60]!r} | said {said[:150]!r} | trace {kinds} | refused {sorted(ep.proven_refused)} | store cart {held(shop)} | names refused listing: {bool(said) and "p-c" in said and "p-c" in ep.proven_refused}')
