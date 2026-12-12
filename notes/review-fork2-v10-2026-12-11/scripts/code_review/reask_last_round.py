"""F11: the deferral arrives in the gate's last round; the code re-asks, and the loop ends without reading the answer.
Usage: python3 -I reask_last_round.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
hoods = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'brand': 'Brandon'})]
STEPS = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False},
         {'step': 'tell the shopper the brand of the chosen hoodie before ordering', 'when': 'order', 'messages': 1, 'reply': False, 'conditional': False}]
for replies in (['Thanks.', 'Let me think about it.', "No, don't order it."], ['Thanks.', 'Let me think about it.', 'Yes, go ahead.']):
    ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, cart=[('p-h1', 1)], steps=16, process=STEPS, replies=replies)
    ep.msg_limit = 4
    plain = ep.ask
    def reader(kind, prompt, *a, plain=plain, shop=shop, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': s['step'], 'done': False, 'lines': []} for s in STEPS], 'call': {'tool': 'message_customer', 'args': {'text': 'For your information, the hoodie is made by Brandon.'}}, 'hold': '', 'needs': []}
            if shop.nmsg == 1:
                return {'steps': [{'step': STEPS[0]['step'], 'done': False, 'lines': []}, {'step': STEPS[1]['step'], 'done': True, 'lines': [1]}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': s['step'], 'done': True, 'lines': [1, 2]} for s in STEPS], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    go, said = ep.gate('order')
    sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
    print(f'v{v} replies={replies} -> go={go} messages={len(sent)} refused={list(ep.refused_baskets.values())}')
    for s, r in zip(sent, replies): print(f'     {s!r} -> {r!r}')
