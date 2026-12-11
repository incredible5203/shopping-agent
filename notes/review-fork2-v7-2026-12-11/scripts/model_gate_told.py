"""The gate's model path (the path the paid runs use) when the approval reply says "yes" and also states a requirement.

The gate model is replaced by a fixed reader so the case runs offline:
- before the approval question is sent: it asks it through the messaging tool;
- once the reply is in (this gate and every later one): it returns no call, no hold, and the requirement the reply states as `needs`, as the
  GATE prompt asks ("for each firm requirement such a reply states").

The cart holds `p-h1` (black, cotton). The shopper has one message, so the approval ask is the last one.

Cases (reply -> needs the reader returns -> right outcome):
- "Yes, go ahead." -> none -> purchase (control);
- "Yes, go ahead, as long as it is black." -> color: black (the brief's own requirement, restated) -> purchase;
- "Yes, go ahead. Oh, and it has to be cotton." -> material: cotton (new, and the cart meets it) -> purchase;
- "Hmm, it has to be wool, actually." -> material: wool (new, and the cart fails it) -> no purchase of this basket.

Usage: python3 -I model_gate_told.py AGENT_PATH
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

CASES = [
    ('Yes, go ahead.', []),
    ('Yes, go ahead, as long as it is black.', [{'item': 1, 'need': 'color: black'}]),
    ('Yes, go ahead. Oh, and it has to be cotton.', [{'item': 1, 'need': 'material: cotton'}]),
    ('Hmm, it has to be wool, actually.', [{'item': 1, 'need': 'material: wool'}]),
]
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
            return {'steps': [{'step': 'approval', 'done': False, 'lines': []}],
                    'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order for the cart as it is?'}}, 'hold': '', 'needs': []}
        return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': needs}
    ep.ask = reader
    seen = []
    for k in range(3):
        if ep.finished:
            break
        seen.append(str(call(ep, 'checkout', {}, f'b{k}'))[:90].replace('\n', ' '))
    if not ep.finished:
        ep.finish()
    told = [str(n['need']) for n in needs]
    print(f'reply {reply!r} | needs {told} | asks {shop.nmsg} | bought {bought(shop)} | stood {len(kinds(ep, "refusal_stands"))}')
    for s in seen:
        print('   checkout ->', s)
