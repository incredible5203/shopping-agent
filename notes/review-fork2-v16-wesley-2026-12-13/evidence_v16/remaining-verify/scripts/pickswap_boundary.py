"""F-A at the guard boundary: the model's checkout with L steps left (L = 2..7), no model revert, the first executed
checkout refused with a relaxation note. Reports, per version, the steps left after the first executed checkout.
Usage: python3 -I -B pickswap_boundary.py AGENT_PATH ..."""
import sys
sys.dont_write_bytecode = True
import json
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining/fixtures')
import finish as H  # noqa: E402
from endgame_fixtures import StoreA, model_call  # noqa: E402
for path in sys.argv[1:]:
    row = []
    for left in range(2, 8):
        m, client = H.load(path)
        A = H.listing('p-a00001', 'Planters', 760, {'material': 'stoneware', 'color': 'white'})
        B = H.listing('p-b00001', 'Planters', 569, {'material': 'stoneware', 'color': 'pink'})
        ep, store = H.episode(m, client, [A, B], [('hanging planter', 'Planters', 1, ['material: stoneware'])], budget=2000, pick='cheapest', steps=50, cart=[('p-a00001', 1)])
        store.__class__ = StoreA; store.refusals = 1; client.handler = store.respond
        store.step = 50 - left; ep.env.step = 50 - left
        first = None
        for n in range(1, 4):
            b, a, r = model_call(ep, n, 'checkout', {})
            if store.calls and store.calls[-1] == 'checkout' and first is None:
                first = ep.left()
            if ep.finished or ep.left() <= 0:
                break
        swapped = any(t.get('kind') == 'pick_swap' and t.get('moved') for t in ep.trace)
        row.append(f"left {left}: swap={'Y' if swapped else 'n'} after-1st-checkout={first} end={store.ended[0] if store.ended else 'none'}")
    print(path.split('/')[-1], ' | '.join(row))
