"""F2: a choose stage with a shelf-offer step AND another ask step. The gate model sends the offer, then the delivery
question. Is the second (non-offer) question rewritten? Usage: python3 -I two_choose_steps.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
shelf = [L('p-c1', 'Cola', 300, {'pack size': '12', 'pack type': 'multipack', 'flavour': 'cherry'}),
         L('p-c2', 'Cola', 90, {'pack size': '1', 'pack type': 'single', 'flavour': 'original'})]
STEPS = [{'step': 'show the shopper what the shelf offers for cola', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False},
         {'step': 'ask the shopper which delivery slot they want before choosing', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
ep, shop = C['episode'](m, client, shelf, [('cola', 'Cola', 1, ['sugar: regular'])], budget=2000, steps=20, process=STEPS, replies=['Any of them is fine.', 'Morning, please.'])
ep.msg_limit = 4
ep.plan_order = [1]
ep.set_lanes({1: ['pack type', 'flavour', 'pack size']})
plain = ep.ask
def reader(kind, prompt, *a, **k):
    if kind == 'gate':
        if shop.nmsg == 0:
            return {'steps': [{'step': s['step'], 'done': False, 'lines': []} for s in STEPS], 'call': {'tool': 'message_customer', 'args': {'text': 'The shelf has a 12-pack cherry cola (300) and a single original cola (90). Which would you like?'}}, 'hold': '', 'needs': []}
        if shop.nmsg == 1:
            return {'steps': [{'step': STEPS[0]['step'], 'done': True, 'lines': [1]}, {'step': STEPS[1]['step'], 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'Which delivery slot would you like: morning or evening?'}}, 'hold': '', 'needs': []}
        return {'steps': [{'step': s['step'], 'done': True, 'lines': [1, 2]} for s in STEPS], 'call': None, 'hold': '', 'needs': []}
    return plain(kind, prompt, *a, **k)
ep.ask = reader
go, said = ep.gate('choose')
print(f'v{v}: go={go}')
for a in shop.log:
    if a[0] == 'message_customer': print('    sent:', a[1]['text'])
