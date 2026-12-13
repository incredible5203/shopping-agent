import sys
sys.dont_write_bytecode = True
import runpy
LIB = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/checks/finish.py', run_name='lib')
L = LIB['listing']
m, client = LIB['load'](sys.argv[1])
silent = [L('p-a', 'Cardigans', 1500, {'material': 'wool', 'fit': 'regular'}), L('p-c', 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
for pick in ('any', 'cheapest'):
    ep, st = LIB['episode'](m, client, silent, [('cardigan', 'Cardigans', 1, ['color: blue'])], budget=5000, pick=pick, steps=40)
    ep.set_cart({'p-a': 1}, 0)
    print(pick, 'item_pick', ep.item_pick(1), 'line_items', ep.line_items(), 'named', ep.named_ids(1), 'needs', ep.needs_now(), 'proven', ep.proven_candidates(1, 0.0), 'holds p-c', ep.need_holds('p-c', 'color: blue', True), 'full', sorted(ep.full))
