"""C5, C6 (review_v4_cases f2) and B6-D1 (review_v5 f1_stock2) retargeted from pick_swap to the machinery v16 still
runs at checkout through silent_hold: line_items, proven_candidates/others_cost, swap_line(line, best, qty, tail()).
Offline fixtures only (finish.py store); no model. Usage: python3 -I -B swapline_cases.py AGENT_PATH"""
import sys, runpy
sys.dont_write_bytecode = True
C = '/work/_tensor/oro/private/oro/forks/fork_2/checks'
V4 = runpy.run_path(C + '/review_v4_cases.py', run_name='v4lib')
LIB, L, episode, MsgStore = V4['LIB'], V4['L'], V4['episode'], V4['MsgStore']
m, client = LIB['load'](sys.argv[1])
out = []
def held(shop): return sorted(i for i, q in shop.cart.items() if q > 0)
# C5: two items on one shelf keep their own lines
cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-b', 'Cardigans', 1200, {'color': 'red', 'material': 'wool'}),
         L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
ep, shop = episode(m, client, cards, [('cardigan', 'Cardigans', 1, ['color: blue']), ('cardigan', 'Cardigans', 1, ['color: red'])], budget=5000, pick='cheapest', cart=[('p-a', 1), ('p-b', 1)])
owned = ep.line_items()
pool1 = [i for i in ep.proven_candidates(1, ep.others_cost(ep.cart_ids(), 'p-a')) if i != 'p-a']
pool2 = [i for i in ep.proven_candidates(2, ep.others_cost(ep.cart_ids(), 'p-b')) if i != 'p-b']
moved = ep.swap_line('p-a', pool1[0], 1, ep.tail()) if pool1 else None
out.append(('C5 via swap_line: owners {p-a:1, p-b:2}, item 1 pool [p-c], item 2 pool [], swap keeps p-b', owned == {'p-a': 1, 'p-b': 2} and pool1 == ['p-c'] and pool2 == [] and moved is True and held(shop) == ['p-b', 'p-c'],
            f'owned {owned} pool1 {pool1} pool2 {pool2} moved {moved} store cart {held(shop)}'))
# C6: the cheaper add is refused: no move, old line stays, the refused listing is barred
listings = [cards[0], cards[2], L('p-h', 'Hoodies', 900, {'color': 'black'})]
ep, shop = episode(m, client, listings, [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])], budget=5000, pick='cheapest', cart=[('p-a', 1), ('p-h', 1)], add_fail=['p-c'])
moved = ep.swap_line('p-a', 'p-c', 1, ep.tail())
out.append(('C6 via swap_line: refused add -> False, store cart [p-a, p-h], p-c in proven_refused, not a candidate again', moved is False and held(shop) == ['p-a', 'p-h'] and 'p-c' in ep.proven_refused and 'p-c' not in ep.proven_candidates(1),
            f'moved {moved} store cart {held(shop)} refused {sorted(ep.proven_refused)} pool {ep.proven_candidates(1)}'))
# B6-D1: the new listing sells out on addition
class TF6Store(MsgStore):
    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        if name == 'cart_set' and args.get('item_id') == 'p-c' and int(args.get('quantity', 1)) > 0:
            self.log.append((name, dict(args))); self.step += 1
            self.cart['p-c'] = int(args.get('quantity', 1))
            self.listings['p-c']['in_stock'] = False
            cart = [{'item_id': i, 'quantity': q, 'price': self.listings[i]['price'], 'in_stock': self.listings[i].get('in_stock', True)} for i, q in self.cart.items() if q > 0]
            obs = {'added': {'item_id': 'p-c', 'in_stock': False, 'price': 1000}, 'cart': cart,
                   'market_event': {'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False, 'target': {'item_id': 'p-c'}}}
            return {'observation': obs, 'finished': False, 'step': self.step}
        return super().respond(body)
cards = [L('p-a', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
         L('p-h', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
basket = [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])]
ep, _ = LIB['episode'](m, client, cards, basket, budget=5000, pick='cheapest', steps=20)
shop = TF6Store({l['item_id']: dict(l) for l in cards}); client.handler = shop.respond
ep.set_cart({'p-a': 1, 'p-h': 1}, 0)
moved = ep.swap_line('p-a', 'p-c', 1, ep.tail())
out.append(('B6 via swap_line: sold out on addition -> False, p-c barred', moved is False and 'p-c' in ep.proven_refused and ep.sold_out('p-c'),
            f'moved {moved} store cart {held(shop)} agent cart {ep.cart_ids()} refused {sorted(ep.proven_refused)}'))
good = 0
for name, ok, seen in out:
    good += bool(ok); print('ok ' if ok else 'BAD', name, '|', seen)
print('passed', good, 'of', len(out), '| has pick_swap:', hasattr(m.Loom, 'pick_swap'))
