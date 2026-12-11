import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
v = sys.argv[1]
m, client = agent(v)
shelf = [L('p-c1', 'Cola', 300, {'pack size': '12', 'pack type': 'multipack', 'flavour': 'cherry', 'sugar content': 'regular'}),
         L('p-c2', 'Cola', 90, {'pack size': '1', 'pack type': 'single', 'flavour': 'original', 'sugar content': 'zero'})]
for case, musts, told in (('shopper already told pack type', ['flavour: cherry'], ['pack type: multipack']),
                          ('request already fixes pack type', ['pack type: multipack'], [])):
    ep, _ = episode(m, client, shelf, [('cola', 'Cola', 1, musts)], budget=2000)
    ep.items[0].told.extend(told)
    type(ep).list_now = lambda self: 3
    type(ep).listing = property(lambda self: True)
    ep.plan_order = [1]
    ep.set_lanes({1: ['pack size', 'sugar content']})
    number, labels = ep.next_ask(ep.lanes, ep.lane_found, ep.lane_spent, ep.lane_used)
    print(f'v{v} {case}: musts={ep.items[0].musts} told={ep.items[0].told} -> asked {labels}: {ep.ask_text(number, labels)!r}')
