"""Part 3 detail: one F-A sweep point, printing every model call's step change and reply head, the store's calls and
the agent trace kinds. Usage: python3 -I -B guard_detail.py AGENT_PATH LEFT keep|revert"""
import sys
sys.dont_write_bytecode = True
import json
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/fixtures')
import finish as H  # noqa: E402
from endgame_fixtures import StoreA, model_call, show  # noqa: E402
path, left, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
m, client = H.load(path)
A = H.listing('p-a00001', 'Planters', 760, {'material': 'stoneware', 'color': 'white', 'style': 'hanging'})
B = H.listing('p-b00001', 'Planters', 569, {'material': 'stoneware', 'color': 'pink', 'style': 'tabletop'})
ep, store = H.episode(m, client, [A, B], [('hanging planter', 'Planters', 1, ['material: stoneware'])], budget=2000, pick='cheapest', steps=50, cart=[('p-a00001', 1)])
store.__class__ = StoreA; store.refusals = 1; client.handler = store.respond
store.step = 50 - left; ep.env.step = 50 - left; ep.brief['pick'] = 'cheapest'
n = 0; reverted = False; k0 = len(store.calls)
for _ in range(6):
    n += 1
    b, a, r = model_call(ep, n, 'checkout', {}); show('model checkout', b, a, r, ep)
    if ep.finished or ep.left() <= 0: break
    if mode == 'revert' and not reverted and 'p-b00001' in ep.cart_ids():
        reverted = True
        for name, args in (('cart_set', {'item_id': 'p-b00001', 'quantity': 0}), ('cart_set', {'item_id': 'p-a00001', 'quantity': 1}), ('cart_show', {})):
            n += 1; b, a, r = model_call(ep, n, name, args); show('model ' + name + ' ' + json.dumps(args)[:30], b, a, r, ep)
            if ep.finished or ep.left() <= 0: break
    if ep.finished or ep.left() <= 0: break
print('  store calls:', store.calls[k0:], '| cart:', store.cart, '| ended:', store.ended)
print('  trace kinds:', [t.get('kind') for t in ep.trace][-25:])
