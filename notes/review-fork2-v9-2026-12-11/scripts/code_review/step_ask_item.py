import sys, runpy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
C = runpy.run_path(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code', 'common.py'), run_name='common')
v = sys.argv[1]
m, client = agent(v)
shelf = [L('p-c1', 'Cola', 300, {'pack type': 'multipack', 'flavour': 'cherry'}),
         L('p-c2', 'Cola', 90, {'pack type': 'single', 'flavour': 'original'}),
         L('p-h1', 'Hoodies', 2000, {'color': 'black', 'material': 'cotton'}),
         L('p-h2', 'Hoodies', 2100, {'color': 'grey', 'material': 'fleece'})]
STEP = [{'step': 'show the shopper what the shelf offers for the cola before choosing', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
ep, shop = C['episode'](m, client, shelf, [('cola', 'Cola', 1, ['sugar: regular']), ('hoodie', 'Hoodies', 1, [])], budget=5000, steps=24, process=STEP, replies=['The first one.'])
ep.msg_limit = 3
ep.plan_order = [1, 2]
ep.set_lanes({1: ['flavour'], 2: ['color', 'material']})
ep.lane_used[1].add('flavour')          # the cola's only planned property was asked earlier
go, said = ep.gate('choose')
sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
print(f'v{v}: sent {sent}')
