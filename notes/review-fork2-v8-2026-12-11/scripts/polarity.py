"""An approval question asked the other way round, so that "no" means consent.

The gate model writes the approval question itself (GATE: "one short sentence or question about that step alone").
Here it asks "Is there anything you would like to change before I place the order?". The shopper consents with "No".
The fixed gate reader returns what GATE asks for:
- "No, go ahead.": no hold, no stated requirement;
- "No, just make sure it is black.": no hold, and the requirement the reply states (the request's own "color: black",
  which the cart meets).

The approval ask is the last message. The loop calls checkout three times, then the final `finish` runs. The cart
holds a fitting black hoodie. Right outcome for both replies: a purchase.

Usage: python3 -I polarity.py AGENT_PATH
"""
import os
import re
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

CASES = [('No, go ahead.', []), ('No, just make sure it is black.', [{'item': 1, 'need': 'color: black'}])]
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}),
           L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
for reply, needs in CASES:
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=14, process=APPROVAL, replies=[reply] * 4)
    ep.msg_limit = 1
    plain = ep.ask

    def reader(kind, prompt, *a, needs=needs, plain=plain, shop=shop, **k):
        if kind != 'gate':
            return plain(kind, prompt, *a, **k)
        if shop.nmsg == 0:
            return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'hold': '', 'needs': [],
                    'call': {'tool': 'message_customer', 'args': {'text': 'Is there anything you would like to change before I place the order?'}}}
        return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': needs}
    ep.ask = reader
    for k in range(3):
        if ep.finished:
            break
        call(ep, 'checkout', {}, f'b{k}')
    if not ep.finished:
        ep.finish()
    print(f'{reply!r:34} | needs {[n["need"] for n in needs]} | asks {shop.nmsg} | bought {bought(shop)} | refusal_stands {len(kinds(ep, "refusal_stands"))} '
          f'| matches HOLD_REPLY: {bool(re.search(m.HOLD_REPLY, reply, re.I))}', flush=True)
