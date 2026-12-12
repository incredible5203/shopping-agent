"""Offline probe (no model, no network): the approval step on v8/v11/v12 when the shopper's reply to the approval ask
is a race confused template that opens with "Hold on", or race 51's no-preference template ending in "instead".

Harness: forks/fork_2/checks/finish.py via the v5 review's common.py (MsgStore answers message_customer from a list;
model calls get 503 and no_credit is set). One fitting hoodie is in the cart; the request's process has one
order-stage approval step. Right outcome for every reply here: bought (nobody refused).

Gate readers:
  M-hold   the gate model asks once, then reads a hold from the reply ("the shopper asks me to repeat that")
  M-nohold the gate model asks once, then reads no hold
  M-reask  the gate model asks; after a reply it re-asks while a message is left, else no call and no hold
  C        the gate model gives no answer (outage or call budget): code_gate decides alone
Usage: python3 -I holdon_probe.py AGENT_PATH"""
import os, re, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-fork2-v5-2026-12-11/scripts/code')
from common import *  # noqa

REPLIES = {
    'r49 Hold-on (confused)': 'Hold on, that was all a bit too clever for my tea break, could you make it plainer?',
    'r50 Hold-on (confused)': "Hold on, I can't follow that bit, and my tea's going cold.",
    'r51 Hold-on (confused)': 'Hold on, that last bit blew right by me like a prairie gust; please repeat it.',
    'r51 instead (no-pref)': "Not something I care about, as I've got a dentist appointment to worry about instead.",
    'r51 Mist (confused, control)': "Mist on the windshield, that's how your last message struck me; please clear it up.",
    'yes (control)': 'Yes, go ahead.',
}
m, client = load(sys.argv[1])
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}),
           L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]


def run(reply, mode, limit):
    ep, shop = episode(m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=14, process=APPROVAL,
                       replies=[reply, 'Yes, go ahead.', 'Yes, go ahead.'])
    ep.msg_limit = limit
    plain = ep.ask
    ask_call = {'tool': 'message_customer', 'args': {'text': 'May I place the order for the cart as it is?'}}

    def reader(kind, prompt, *a, **k):
        if kind != 'gate':
            return plain(kind, prompt, *a, **k)
        if mode == 'C':
            return None
        base = {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'needs': []}
        if shop.nmsg == 0:
            return {**base, 'call': ask_call, 'hold': ''}
        if mode == 'M-hold':
            return {**base, 'call': None, 'hold': 'the shopper asks me to repeat that before going on'}
        if mode == 'M-nohold':
            return {**base, 'call': None, 'hold': ''}
        if mode == 'M-reask':
            last = shop.replies[min(shop.nmsg - 1, len(shop.replies) - 1)]
            if last.startswith('Yes'):
                return {**base, 'steps': [{'step': 'approval', 'done': True, 'lines': []}], 'call': None, 'hold': ''}
            return {**base, 'call': ask_call if ep.msg_used < ep.msg_limit else None, 'hold': ''}
    ep.ask = reader
    for k in range(3):
        if ep.finished:
            break
        call(ep, 'checkout', {}, f'b{k}')
    if not ep.finished:
        ep.finish()
    end = shop.ended[0] if shop.ended else 'none'
    return f'asks {shop.nmsg} | ended {end:8} | refusal_stands {len(kinds(ep, "refusal_stands"))} | recorded {bool(ep.refused_baskets)}'


print('agent', os.path.basename(sys.argv[1]))
for limit in (1, 2):
    for mode in ('M-hold', 'M-nohold', 'M-reask', 'C'):
        for label, reply in REPLIES.items():
            print(f'msg_limit {limit} | {mode:8} | {label:30} | HOLD_REPLY {bool(re.search(m.HOLD_REPLY, reply, re.I))!s:5} | {run(reply, mode, limit)}', flush=True)
