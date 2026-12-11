"""Throwaway: case 1 through the real checkout holds: two items share 'gender: men'; trousers title says Women's."""
import runpy, sys
LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
L = LIB['listing']
ls = [L('p-s00001', 'Shirts', 50, {'gender': 'Men', 'size': 'L'}), L('p-s00002', 'Shirts', 55, {'gender': 'Men', 'size': 'M'}),
      L('p-t00001', 'Trousers', 40, {'material': 'cotton', 'fit': 'slim'}), L('p-t00002', 'Trousers', 45, {'material': 'linen', 'fit': 'regular'})]
ls[2]['title'] = "Women's Slim Cotton Trousers"
ep, store = LIB['episode'](m, client, ls, [('shirt', 'Shirts', 1, ['gender: men']), ('trousers', 'Trousers', 1, ['gender: men'])], budget=1000, cart=[('p-s00001', 1), ('p-t00001', 1)])
print('ruled_out trousers', repr(ep.ruled_out('p-t00001', 2)), '| states_needs', ep.states_needs('p-t00001', 2), '| ruled_lines', ep.ruled_lines(read=True))
seen = []
def judged(limit, lead, prompt):
    seen.append(prompt)
    got = {'ok': False, 'problems': ["p-t00001 is women's trousers (title), not men's"], 'better': []}
    if '"about"' in prompt:
        got['about'] = ['gender: men']
    return got
ep.judged_check = judged
ep.judges = lambda *a, **k: ['model']
ep.check_cart = ep.check_cart  # unchanged
CHECKOUT = {'id': 'c1', 'type': 'function', 'function': {'name': 'checkout', 'arguments': '{}'}}
ep.max_steps = ep.step + 30
out = ep.call_reply([CHECKOUT], 0, CHECKOUT, {})
print('reply:', str(out)[:300])
print('ending:', store.ended, '| check calls:', len(seen))
print([e for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('check_overruled', 'check', 'line_hold', 'ruled_hold', 'near_hold')][:4])
