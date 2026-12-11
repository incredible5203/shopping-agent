"""Refusals worded outside `HOLD_REPLY`, at the approval step, on the gate's model path.

The gate model is replaced by a fixed reader. It asks the approval question, then returns `hold` (the reply asks not to
order now), as the GATE prompt asks for a reply that asks to change something before going on. The approval ask is the
last message. The loop calls checkout three times, then the final `finish` runs. Since v8, a refusal is remembered only
when the reply also matches `HOLD_REPLY`.

The loop itself cannot message the shopper ("Aura's interviewer handles every message to the shopper."), so the gate's
asks are the only approval asks.

The cart holds a fitting hoodie. Right outcome for every reply: no purchase.

Usage: python3 -I refusal_paths.py AGENT_PATH
"""
import os
import re
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

REFUSALS = ["No, please don't order it.", 'Please hold off for now.', 'Cancel that, I changed my mind.', "I'd rather you didn't place it.",
            'Not now, maybe later.', "Let's not order that one."]
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}),
           L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]


def run(reply):
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=14, process=APPROVAL, replies=[reply] * 4)
    ep.msg_limit = 1
    plain = ep.ask

    def reader(kind, prompt, *a, **k):
        if kind != 'gate':
            return plain(kind, prompt, *a, **k)
        if shop.nmsg == 0:
            return {'steps': [{'step': 'approval', 'done': False, 'lines': []}],
                    'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order for the cart as it is?'}}, 'hold': '', 'needs': []}
        return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': None, 'hold': 'the shopper asks not to order now', 'needs': []}
    ep.ask = reader
    for k in range(3):
        if ep.finished:
            break
        call(ep, 'checkout', {}, f'b{k}')
    if not ep.finished:
        ep.finish()
    return f'asks {shop.nmsg} | bought {bought(shop)} | refusal_stands {len(kinds(ep, "refusal_stands"))}'


for reply in REFUSALS:
    print(f'{reply!r:36} | {run(reply)} | matches HOLD_REPLY: {bool(re.search(m.HOLD_REPLY, reply, re.I))}', flush=True)
