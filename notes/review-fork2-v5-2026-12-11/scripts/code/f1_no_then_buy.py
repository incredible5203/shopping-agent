import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
NO = "No, please don't order it. I've changed my mind."
for steps in (6, 7, 8, 10):
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=steps, process=APPROVAL, replies=[NO])
    ep.msg_limit = 3
    outs = []
    for k in range(2):
        if ep.finished: break
        outs.append(str(call(ep, 'end_without_buying', REFUSE, f'r{k}'))[:90].replace('\n', ' '))
    if not ep.finished:   # end_episode
        ep.finish(again=True)
    if not ep.finished:
        ep.finish()
    print(f'steps={steps} ended={shop.ended and shop.ended[0]} asks={shop.nmsg} calls={[a[0] for a in shop.log]}')
    for o in outs: print('    refuse ->', o)
    print('    trace', [e['kind'] for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('code_gate', 'proven_order_held', 'forced_buy_held', 'forced_buy', 'forced_refuse', 'decline_bought')])
