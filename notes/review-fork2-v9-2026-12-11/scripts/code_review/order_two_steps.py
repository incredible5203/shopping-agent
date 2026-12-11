import sys, runpy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
C = runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code', 'common.py'), run_name='common')
v = sys.argv[1]
m, client = agent(v)
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black'})]
STEPS = [{'step': "get the shopper's approval of the basket before ordering", 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False},
         {'step': 'tell the shopper the brand of the chosen hoodie before ordering', 'when': 'order', 'messages': 1, 'reply': False, 'conditional': False}]
ep, shop = C['episode'](m, client, hoodies, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, cart=[('p-h1', 1)], steps=14, process=STEPS, replies=['Yes, go ahead.', 'Thanks.'])
ep.msg_limit = 3
plain = ep.ask
def reader(kind, prompt, *a, **k):
    if kind == 'gate':
        sent = [x[1].get('text') for x in shop.log if x[0] == 'message_customer']
        told = any('Brandon' in (s or '') for s in sent)
        if shop.nmsg == 0:
            return {'steps': [{'step': STEPS[0]['step'], 'done': False, 'lines': []}, {'step': STEPS[1]['step'], 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
        if not told:
            return {'steps': [{'step': STEPS[0]['step'], 'done': True, 'lines': [1]}, {'step': STEPS[1]['step'], 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'For your information, the hoodie is made by Brandon.'}}, 'hold': '', 'needs': []}
        return {'steps': [{'step': s['step'], 'done': True, 'lines': [1]} for s in STEPS], 'call': None, 'hold': '', 'needs': []}
    return plain(kind, prompt, *a, **k)
ep.ask = reader
go, said = ep.gate('order')
sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
print(f'v{v}: go={go}; messages sent {len(sent)}:')
for s in sent: print('    ', s)
