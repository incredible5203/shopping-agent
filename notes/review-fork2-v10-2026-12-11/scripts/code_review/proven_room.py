"""F8: order_proven's new choose step spends a message and a step before the room check of cart_basket.
Two items, empty cart, a choose-stage shelf-offer step, 3 steps left. Usage: python3 -I proven_room.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
ls = [L('p-c1', 'Cardigans', 1500, {'color': 'blue', 'material': 'wool'}), L('p-h1', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
SHOW = [{'step': 'show the shopper what the shelf offers before choosing', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
for steps in (3, 4):
    ep, shop = C['episode'](m, client, ls, [('cardigan', 'Cardigans', 1, ['color: blue']), ('hoodie', 'Hoodies', 1, ['color: black'])], budget=5000, steps=40, process=SHOW, replies=['Pick any; I have no favourite there, truly.'])
    ep.msg_limit = 2
    ep.max_steps = ep.step + steps
    got = ep.order_proven('finish')
    sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
    print(f"v{v} steps left {steps}: order_proven={got} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)} messages={len(sent)} trace={[t['kind'] for t in ep.trace if isinstance(t, dict) and t.get('kind','').startswith('proven')]}")
