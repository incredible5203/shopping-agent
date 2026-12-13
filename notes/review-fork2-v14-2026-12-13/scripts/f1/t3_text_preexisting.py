"""Is F1-A's over-match new with F1, or does v13's own text test (silent_on's `_near_holds(value, text)` over the
record's top-level string fields) already make it? Nested-facts records (so the line is in ep.full), with the
misleading words placed in a top-level 'description' string instead of the facts block. v13 vs v14 silent_on and the
checkout path.
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import vlib as V

ALL = V.load_all()
A, B = 'p-a00000000001', 'p-b00000000002'
CASES = [
    ('jacket', 'Rain Jackets', 'water resistance: waterproof', 'Waterproof: No. Light shell for dry days.', {'water resistance': 'waterproof', 'material': 'nylon'}),
    ('socks', 'Socks', 'size: 10', 'Pack of 10 crew socks.', {'size': '10', 'material': 'cotton'}),
    ('mug', 'Mugs', 'dishwasher safe: yes', 'Microwave safe: yes. Hand wash.', {'dishwasher safe': 'yes', 'material': 'ceramic'}),
    ('boots', 'Boots', 'material: leather', 'Faux leather upper.', {'material': 'leather', 'sole': 'rubber'}),
    ('generator', 'Generators', 'wattage: 1000 watts', 'Surge rating 10000 watts.', {'wattage': '1000 watts', 'fuel': 'gas'}),
    ('lamp', 'Lamps', 'condition: new', 'New arrival 2024.', {'condition': 'new', 'finish': 'brass'}),
]
for item, aisle, need, desc, fb in CASES:
    print(need, '| A description:', repr(desc))
    for ver in ('v13', 'v14'):
        m, c = ALL[ver]
        recs = {A: V.rec(A, f'{item} classic', aisle, 50, {'fit': 'regular', 'origin': 'imported'}, description=desc),
                B: V.rec(B, f'{item} everyday', aisle, 60, fb)}
        ep, shop = V.make(m, c, recs, [(item, aisle, 1, [need])], {A: 1}, seen=[A, B])
        so = ep.silent_on(A, need)
        out = V.checkout(ep, shop)
        print(f'   {ver}: A in full={A in ep.full} silent_on(A)={so} events={out["events"]} -> {out["ended"]} {out["bought"]}')
