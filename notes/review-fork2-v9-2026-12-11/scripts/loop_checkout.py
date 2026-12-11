"""P1 on the loop's own checkout, the purchase path the model uses most.

The plan's P1 lists the loop's checkout first among the purchase entry points that run one basket check
(`basket_faults`). In v9 the check runs in `finish`, `order_proven`, the review purchase (`carry_plan`) and
`swap_checkout`, but not in `call_reply`/`buy_holds`. These cases send the model's checkout through `call_reply`,
with the cart as given (no approval step, enough steps):
- 2 units carted where the item asks for 1;
- a line over the whole-order budget;
- control: a valid cart.

Right outcome: the first two are not bought as carted (mended or held); the control is bought.

Usage: python3 -I loop_checkout.py AGENT_PATH
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'black', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
for name, cart, budget in (('2 units where 1 is asked', [('p-h1', 2)], 10000), ('a line over the budget', [('p-h2', 1)], 4000),
                           ('control: a valid cart', [('p-h1', 1)], 4000)):
    ep, shop = episode(m, client, hoodies, one, budget=budget, cart=cart, steps=20)
    seen = []
    for k in range(3):
        if ep.finished:
            break
        seen.append(str(call(ep, 'checkout', {}, f'b{k}'))[:110].replace('\n', ' '))
    print(f'{name:28} | bought {bought(shop)} | basket_invalid traces {len(kinds(ep, "basket_invalid"))}')
    for s in seen:
        print('      checkout ->', s)
