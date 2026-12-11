import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
v = sys.argv[1]
m, client = agent(v)
# request budget read in dollars (30), store prices in cents (2500 = $25): v8's cart_faults/completion checks
# skip a total above 10x the budget as a unit mismatch; basket_faults has no such guard.
ls = [L('p-x', 'Hoodies', 2500, {'color': 'black'})]
ep, st = episode(m, client, ls, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=30, steps=8, cart=[('p-x', 1)])
ep.brief['budget_unit'] = 'dollars'
ep.finish()
print(f'v{v}: ended={bought(st)}', [t.get('faults') for t in kinds(ep, {'basket_invalid'})])
