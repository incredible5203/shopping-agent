"""Part 3: F-A (endgame_fixtures.py, copied from notes/review-fork2-v15-2026-12-13/evidence_v15/remaining/fixtures)
swept over the steps left at the model's checkout (L = 2..7 of 50; from L = 8 the harness store lacks calls the longer code paths make, so it cannot judge them), for v15, v16, v0 and three scratch copies of v15
with a narrower pick_swap guard:
  g1 = left() >= tail() + value_room (12)          (silent_hold's guard)
  g2 = left() >= tail() + 6                        (its 2 writes + a model revert's 2 + a refused finish and a retry)
  g3 = left() >= tail() + gate_steps + hold_keep   (2 + 3; the review task's example)
Two scripted models: 'keep' checks out again after a code swap; 'revert' puts its own line back (2 cart writes and a
cart view), then checks out (as in 25 of the 41 recorded local swaps). The store refuses the first executed checkout
with a relaxation note. Reported per L: swap (Y/n), steps left after the first executed checkout, and the end.
No model, no network. Usage: python3 -I -B guard_sweep.py AGENT_PATH ..."""
import sys
sys.dont_write_bytecode = True
import json, io, contextlib
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/fixtures')
import finish as H  # noqa: E402
from endgame_fixtures import StoreA, model_call  # noqa: E402

def one(path, left, revert):
    m, client = H.load(path)
    A = H.listing('p-a00001', 'Planters', 760, {'material': 'stoneware', 'color': 'white', 'style': 'hanging'})
    B = H.listing('p-b00001', 'Planters', 569, {'material': 'stoneware', 'color': 'pink', 'style': 'tabletop'})
    ep, store = H.episode(m, client, [A, B], [('hanging planter', 'Planters', 1, ['material: stoneware'])], budget=2000, pick='cheapest', steps=50, cart=[('p-a00001', 1)])
    store.__class__ = StoreA; store.refusals = 1; client.handler = store.respond
    store.step = 50 - left; ep.env.step = 50 - left; ep.brief['pick'] = 'cheapest'
    first = None; n = 0; reverted = False
    for _ in range(4):
        n += 1
        b, a, r = model_call(ep, n, 'checkout', {})
        if store.calls and store.calls[-1] == 'checkout' and first is None and a > b:
            first = ep.left()
        if ep.finished or ep.left() <= 0:
            break
        if revert and not reverted and 'p-b00001' in ep.cart_ids():
            reverted = True
            for name, args in (('cart_set', {'item_id': 'p-b00001', 'quantity': 0}), ('cart_set', {'item_id': 'p-a00001', 'quantity': 1}), ('cart_show', {})):
                n += 1; model_call(ep, n, name, args)
                if ep.finished or ep.left() <= 0:
                    break
        if ep.finished or ep.left() <= 0:
            break
    swapped = any(t.get('kind') == 'pick_swap' and t.get('moved') for t in ep.trace)
    end = store.ended[0] + ':' + ','.join(k for k, v in store.ended[1].items() if v) if store.ended else 'none'
    return f"{'Y' if swapped else 'n'}/{first if first is not None else '-'}/{end}"

for path in sys.argv[1:]:
    for revert in (False, True):
        row = []
        for left in range(2, 8):
            with contextlib.redirect_stdout(io.StringIO()):
                got = one(path, left, revert)
            row.append(f'L{left}:{got}')
        print(path.split('/')[-1][:28].ljust(28), 'revert' if revert else 'keep  ', ' '.join(row))
