import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import *
m, client = load(sys.argv[1])
CHOOSE = [{'step': 'show the shopper the matching options and let them pick one before anything goes in the cart', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 3900, {'color': 'black', 'material': 'fleece'})]
one = [('hoodie', 'Hoodies', 1, ['color: black'])]
for path in ('order_proven(refuse call)', 'finish(again=True)'):
    ep, shop = episode(m, client, hoodies, one, budget=4000, steps=12, process=CHOOSE, replies=['The fleece one, p-h2, please.'])
    ep.msg_limit = 3
    print('gate_due(choose) before:', ep.gate_due('choose'))
    if path.startswith('order'):
        ep.order_proven('refuse call')
    else:
        ep.finish(again=True)
    print(path, '| ended', shop.ended, '| messages sent', shop.nmsg, '| calls', [a[0] for a in shop.log])
