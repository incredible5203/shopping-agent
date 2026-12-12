"""F12 in the loop: the shopper told a limit/exclusion/alternative during the interview, the cart line meets it, the
check model gives no verdict (offline). The model checks out repeatedly. Usage: python3 -I silent_loop.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
CASES = [({'color': 'blue', 'fit': 'regular'}, 'color: not red'),
         ({'screen size': '55 inches', 'brand': 'Acme'}, 'screen size: at least 50 inches'),
         ({'material': 'linen', 'fit': 'regular'}, 'material: cotton or linen'),
         ({'color': 'blue', 'fit': 'regular'}, 'color: blue')]
for facts, need in CASES:
    ep, shop = C['episode'](m, client, [L('p-1', 'Hoodies', 1000, facts)], [('hoodie', 'Hoodies', 1, [])], budget=5000, cart=[('p-1', 1)], steps=30)
    ep.items[0].told.append(need)
    outs = []
    for k in range(5):
        if ep.finished: break
        outs.append(str(C['call'](ep, 'checkout', {}, f'b{k}'))[:120].replace('\n', ' '))
    print(f"v{v} told {need!r:36s} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)} checkouts tried={len(outs)} steps used={shop.step}")
    print('     first ->', outs[0])
