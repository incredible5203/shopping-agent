import sys, runpy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
C = runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code', 'common.py'), run_name='common')
v = sys.argv[1]
m, client = agent(v)
shelf = [L('p-c1', 'Cola', 300, {'pack size': '12', 'pack type': 'multipack', 'flavour': 'cherry'}),
         L('p-c2', 'Cola', 90, {'pack size': '1', 'pack type': 'single', 'flavour': 'original'})]
STEP = [{'step': 'ask the shopper which delivery slot they want before choosing', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
for proposed in ('Which delivery slot would you like: morning or evening?',
                 'Before I pick, which brand do you usually buy?'):
    ep, shop = C['episode'](m, client, shelf, [('cola', 'Cola', 1, ['sugar: regular'])], budget=2000, steps=20, process=STEP, replies=['Morning, please.'])
    ep.msg_limit = 3
    ep.plan_order = [1]
    ep.set_lanes({1: ['pack type', 'flavour']})
    plain = ep.ask
    def reader(kind, prompt, *a, plain=plain, shop=shop, proposed=proposed, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': STEP[0]['step'], 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': proposed}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': STEP[0]['step'], 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    try:
        go, said = ep.gate('choose')
    except Exception as e:
        go, said = 'EXC', repr(e)
    sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
    print(f'v{v} model proposed {proposed!r}\n    sent: {sent}\n    go={go}')
