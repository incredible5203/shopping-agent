"""Probe: under a cheapest pick, which listing does order_proven buy on the model's decline when the cart holds a
proven listing and a cheaper proven listing was read? (no model; finish.py harness, read-only)
Usage: python3 -I -B proven_held_cheapest.py AGENT_PATH ..."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining/fixtures')
import endgame_v16 as X
H = X.H
for p in sys.argv[1:]:
    A = H.listing('p-a00001', 'Decorations', 900, {'color': 'blue', 'material': 'glass'})
    B = H.listing('p-b00001', 'Decorations', 500, {'color': 'blue', 'material': 'glass'})
    m, ep, store = X.setup(p, [A, B], [('decoration', 'Decorations', 1, ['color: blue'])], 'cheapest', [('p-a00001', 1)], int(__import__('os').environ.get('LEFT', '6')))
    store.refusals = 0
    pb = ep.proven_basket() if hasattr(ep, 'proven_basket') else 'n/a'
    log = X.run_script(ep, store, [('end_without_buying', {'reason': 'Nothing in the store fits the request.'})])
    print(p.split('/')[-1], '| proven_basket:', pb, '| ended:', store.ended, '| trace', X.kinds(ep))
    for l in log: print('    ', l[:260])
