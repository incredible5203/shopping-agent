"""The shopper refuses the order at every approval ask, and the loop model keeps calling checkout.
v6 reuses a held approval only within the step it was given (B5), so each later checkout asks again. The question is
whether a refusal is ever turned into a purchase once the messages run out.
Usage: python3 -I repeated_no.py AGENT_PATH"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
NO = "No, please don't order it. I've changed my mind."
for limit, steps in ((3, 14), (2, 14)):
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=steps, process=APPROVAL, replies=[NO] * 6)
    ep.msg_limit = limit
    outs = []
    for k in range(5):
        if ep.finished:
            break
        out = call(ep, 'checkout', {}, f'b{k}')
        outs.append((k, shop.nmsg, str(out)[:70].replace('\n', ' ')))
    print(f'message limit {limit}: ended {shop.ended} | asks {shop.nmsg} | calls {[a[0] for a in shop.log]}')
    for o in outs:
        print('   checkout', o)
