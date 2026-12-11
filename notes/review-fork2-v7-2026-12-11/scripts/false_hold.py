"""The code path of the approval gate (`code_gate`, used when the gate model gives no answer) on approval replies that
its hold rule (`HOLD_REPLY`) reads as a hold.

"No special demand on that matter, madam, so carry on." is a recorded race-47/48 shopper reply to "Shall I go ahead and
place the order ...?" (two of the 67 approval-like messages). "No problem, go ahead." is the same form. Both are
consent. "No, please don't order it." is a refusal; "Yes, go ahead." is the control.

The cart holds a fitting hoodie. The shopper gives the same reply to every ask. The loop calls checkout three times,
then the episode's final `finish` runs. The case is run with 1 and with 3 messages.

Right outcome: a purchase for the three consents, no purchase for the refusal.

Usage: python3 -I false_hold.py AGENT_PATH
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

REPLIES = ['No special demand on that matter, madam, so carry on.', 'No problem, go ahead.', 'Yes, go ahead.', "No, please don't order it."]
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}),
           L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
for limit in (1, 3):
    for reply in REPLIES:
        ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=14, process=APPROVAL, replies=[reply] * 6)
        ep.msg_limit = limit
        for k in range(3):
            if ep.finished:
                break
            call(ep, 'checkout', {}, f'b{k}')
        if not ep.finished:
            ep.finish()
        print(f'messages {limit} | reply {reply!r} | asks {shop.nmsg} | bought {bought(shop)} | code_gate {len(kinds(ep, "code_gate"))} '
              f'| refusal_stands {len(kinds(ep, "refusal_stands"))}', flush=True)
