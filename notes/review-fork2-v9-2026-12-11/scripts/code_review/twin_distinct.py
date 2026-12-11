import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
v = sys.argv[1]
m, client = agent(v)
# Facts as on the qualifying catalogue's "Dining Room Sets" aisle: "table size" (measures) and
# "table features" (kinds: bench seating, extendable) are two different properties.
shelf = [L('p-d1', 'Dining Room Sets', 9000, {'table size': '120 x 70 x 74 cm', 'table features': 'bench seating', 'seating capacity': '4', 'material': 'wood'}),
         L('p-d2', 'Dining Room Sets', 8000, {'table size': '80 cm', 'table features': 'extendable', 'seating capacity': '6', 'material': 'metal'}),
         L('p-d3', 'Dining Room Sets', 7000, {'table size': '120x60 cm', 'table features': 'bench seating', 'seating capacity': '4', 'material': 'wood'})]
for width in (3, 1):
    ep, _ = episode(m, client, shelf, [('dining set', 'Dining Room Sets', 1, [])], budget=20000)
    type(ep).list_now = (lambda w: (lambda self: w))(width)
    type(ep).listing = property(lambda self: True)
    ep.plan_order = [1]
    ep.set_lanes({1: ['table size', 'seating capacity', 'material']})
    number, labels = ep.next_ask(ep.lanes, ep.lane_found, ep.lane_spent, ep.lane_used)
    print(f'v{v} width {width}: planned lane {ep.lanes[1]} -> asked {labels}')
    print('    text:', ep.ask_text(number, labels))
    if width == 3:
        # the shopper names a no-preference reply for the first listed subject ("table features" is a decoy)
        ep.settle(number, labels, False, [], False)
        print('    after a no-preference reply, settled:', sorted(ep.lane_used[1]))
        n2, l2 = ep.next_ask(ep.lanes, ep.lane_found, ep.lane_spent, ep.lane_used)
        print('    next ask:', l2)
