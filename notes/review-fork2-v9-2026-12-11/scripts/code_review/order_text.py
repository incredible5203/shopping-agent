import sys, runpy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
C = runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code', 'common.py'), run_name='common')
v = sys.argv[1]
m, client = agent(v)
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'size': 'M'})]
for step, proposed in (('confirm the delivery address with the shopper before ordering', 'Can you confirm the delivery address is still 12 Mill Lane?'),
                       ('check with the shopper that size M is ok before ordering', 'I picked the black hoodie in size M. Is size M ok for you?')):
    STEP = [{'step': step, 'when': 'order', 'messages': 1, 'reply': True, 'conditional': False}]
    ep, shop = C['episode'](m, client, hoodies, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, cart=[('p-h1', 1)], steps=10, process=STEP, replies=['Yes.'])
    ep.msg_limit = 2
    plain = ep.ask
    def reader(kind, prompt, *a, plain=plain, shop=shop, proposed=proposed, step=step, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': step, 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': proposed}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': step, 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    go, said = ep.gate('order')
    sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
    print(f'v{v} step {step!r}\n    model proposed: {proposed!r}\n    sent: {sent}')
