"""Sold-out-on-add replies on the cart-writing paths SR does not cover (offline, no model, no network).

SR (v17) drops a listing that a sold-out-on-add reply left in the cart, but only inside `silent_hold` after a failed
`swap_line`. This fixture asks whether the other code paths that write the cart detect the same reply:
- `cart_basket` (D2's proven order, used by `order_proven`);
- `run_cart` (used by `sound_end`'s proven basket and others).

The store, the listing helper and the episode builder are those of `forks/fork_2/checks/finish.py`; the sold-out
store is copied from `forks/fork_2/analysis/v17-build/sr_fixtures.py` (Wesley's `swap_fixtures.py`).

Usage (repository root):  python3 -I -B sold_out_paths.py AGENT_PATH [AGENT_PATH ...]
"""
import copy
import os
import runpy
import sys

sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(os.path.join(ROOT, 'forks', 'fork_2', 'checks', 'finish.py'), run_name='lib')
L = LIB['listing']


class Shop(LIB['Store']):
    def __init__(self, listings, stock_out_on_add=()):
        super().__init__(listings)
        self.soa, self.log = set(stock_out_on_add), []

    def respond(self, body):
        a = body.get('action') or {}
        name, args = a.get('name'), a.get('args') or {}
        self.log.append((name, dict(args)))
        if name == 'cart_set' and args.get('item_id') in self.soa and int(args.get('quantity', 1)) > 0:
            self.step += 1
            i = args['item_id']
            self.cart[i] = int(args.get('quantity', 1))
            self.listings[i]['in_stock'] = False
            cart = [{'item_id': k, 'quantity': q, 'price': self.listings[k]['price'],
                     'in_stock': self.listings[k].get('in_stock', True)} for k, q in self.cart.items() if q > 0]
            return {'observation': {'added': {'item_id': i, 'in_stock': False}, 'cart': cart,
                                    'market_event': {'kind': 'stockout', 'in_stock_before': True,
                                                     'in_stock_after': False, 'target': {'item_id': i}}},
                    'finished': False, 'step': self.step}
        return super().respond(body)


def episode(m, client, listings, items, cart, soa):
    ep, st = LIB['episode'](m, client, copy.deepcopy(listings), items, budget=5000, pick='cheapest', steps=40)
    shop = Shop(st.listings, stock_out_on_add=soa)
    client.handler = shop.respond
    ep.set_cart(dict(cart), 0)
    return ep, shop


def held(shop):
    return sorted(i for i, q in shop.cart.items() if q > 0)


def main():
    lst = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}),
           L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
    items = [('cardigan', 'Cardigans', 1, ['color: blue'])]
    for path in sys.argv[1:]:
        m, client = LIB['load'](path)
        tag = os.path.basename(path)
        ep, shop = episode(m, client, lst, items, [('p-a', 1)], ['p-c'])
        got = ep.cart_basket({'p-c': 1}, 'fixture')
        print(f"{tag} cart_basket: returned {got!r} | store cart {held(shop)} | refused {sorted(ep.proven_refused)} "
              f"| p-c sold out {ep.sold_out('p-c')} | cart_ids {ep.cart_ids()}")
        ep, shop = episode(m, client, lst, items, [('p-a', 1)], ['p-c'])
        got = ep.run_cart({'p-c': 1}, ['p-a'], 1)
        print(f"{tag} run_cart: returned {got!r} | store cart {held(shop)} | refused {sorted(ep.proven_refused)} "
              f"| p-c sold out {ep.sold_out('p-c')} | cart_ids {ep.cart_ids()}")


if __name__ == '__main__':
    main()
