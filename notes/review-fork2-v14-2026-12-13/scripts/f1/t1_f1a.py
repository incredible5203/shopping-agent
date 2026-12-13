"""F1-A, independent: silent_on and the checkout path on v13 vs v14 with the replica record shape (facts block).
Part 1: nested-facts cases (the reviewer's classes, rebuilt, some with int values). Need given as a request-stated must
(musts), not a heard one, to vary from the reviewer's setup.
Part 2: the same misleading text placed at the TOP LEVEL of a flat record (no facts dict): does v13 already read it as
"not silent" through its existing text test (agent_v13.py silent_on, `_near_holds(value, text)`)?
"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import vlib as V

ALL = V.load_all()
A, B = 'p-a00000000001', 'p-b00000000002'
CASES = [
    ('waterproof vs specs "Waterproof: No"', 'jacket', 'Rain Jackets', 'water resistance: waterproof', {'specs': 'Waterproof: No', 'material': 'nylon'}, {'water resistance': 'waterproof', 'material': 'nylon'}),
    ('size 10 vs int pack count 10', 'socks', 'Socks', 'size: 10', {'pack count': 10, 'material': 'cotton'}, {'size': '10', 'material': 'cotton'}),
    ('dishwasher safe yes vs microwave safe yes', 'mug', 'Mugs', 'dishwasher safe: yes', {'microwave safe': 'yes', 'material': 'ceramic'}, {'dishwasher safe': 'yes', 'material': 'ceramic'}),
    ('leather vs upper faux leather', 'boots', 'Boots', 'material: leather', {'upper': 'faux leather', 'sole': 'rubber'}, {'material': 'leather', 'sole': 'rubber'}),
    ('1000 watts vs surge 10000 watts', 'generator', 'Generators', 'wattage: 1000 watts', {'surge rating': '10000 watts', 'fuel': 'gas'}, {'wattage': '1000 watts', 'fuel': 'gas'}),
    ('condition new vs options new arrival', 'lamp', 'Lamps', 'condition: new', {'options': 'new arrival 2024', 'finish': 'brass'}, {'condition': 'new', 'finish': 'brass'}),
    ('intended: light effects flashing vs light_features', 'sneakers', 'Sneakers', 'light effects: flashing', {'light_features': 'flashing', 'material': 'mesh'}, {'light effects': 'flashing', 'material': 'mesh'}),
    ('control: negation before value "not waterproof"', 'jacket', 'Rain Jackets', 'water resistance: waterproof', {'specs': 'not waterproof', 'material': 'nylon'}, {'water resistance': 'waterproof', 'material': 'nylon'}),
]


def run(ver, case, flat, drive=True, cheaper=True):
    title, item, aisle, need, fa, fb = case
    m, c = ALL[ver]
    if flat:
        ra = V.rec(A, f'{item} classic', aisle, 50, None, **{k: (v if isinstance(v, str) else v) for k, v in fa.items()})
        rb = V.rec(B, f'{item} everyday', aisle, 40 if cheaper else 60, None, **fb)
    else:
        ra = V.rec(A, f'{item} classic', aisle, 50, fa)
        rb = V.rec(B, f'{item} everyday', aisle, 40 if cheaper else 60, fb)
    recs = {A: ra, B: rb}
    ep, shop = V.make(m, c, recs, [(item, aisle, 1, [need])], {A: 1}, seen=[A, B])
    so = ep.silent_on(A, need)
    hb = ep.need_holds(B, need, True)
    ha = ep.need_holds(A, need, True)
    out = V.checkout(ep, shop) if drive else {}
    return so, ha, hb, out


for flat in (False, True):
    print('=== PART', 2 if flat else 1, '(flat record, facts at top level)' if flat else '(nested facts block)')
    for case in CASES:
        print(case[0], '| need', repr(case[3]))
        for ver in ('v13', 'v14'):
            so, ha, hb, out = run(ver, case, flat)
            print(f'   {ver}: silent_on(A)={so} strict_holds A={ha} B={hb} | searches={out["searches"]} events={out["events"]} -> {out["ended"]} {out["bought"]}')
