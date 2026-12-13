"""VR fixtures for v17 (offline, no model): `silent_on` on small records, against the plan's cases.

Each case is (wanted need, record facts, title), with the verdict expected under VR (a neutral 'brand' fact is added
so the record has a facts block, and the record is marked opened): 'silent' (no value-only
evidence) or 'stated'. The first seven are the loose matches of Wesley's v14 review; the rest are true statements
that must still count. Usage: python3 -I -B vr_fixtures.py AGENT_PATH
"""
import runpy
import sys

sys.dont_write_bytecode = True
LIB = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/checks/finish.py', run_name='lib')
L = LIB['listing']
m, client = LIB['load'](sys.argv[1])
CASES = [
    ('water resistance: waterproof', {'water rating': 'Waterproof: No'}, 'Rain jacket', 'silent'),
    ('size: 10', {'weight': '10 oz'}, 'Running shoe', 'silent'),
    ('upper: leather', {'material': 'faux leather'}, 'Ankle boot', 'silent'),
    ('fabric: silk', {'material': 'silky polyester'}, 'Scarf', 'silent'),
    ('power: 1000 watts', {'output': '10000 watts'}, 'Heater', 'silent'),
    ('form factor: 2.5', {'encryption': '256-bit aes'}, 'SSD drive', 'silent'),
    ('form factor: 2.5', {'operating temperature': '25°C to 70°C'}, 'SSD drive', 'silent'),
    ('light effects: flashing', {'light features': 'flashing'}, 'Ceiling light', 'stated'),
    ('water resistance: no waterproof', {'water resistant': 'no waterproof'}, 'Watch', 'stated'),
    ('fastening: slip-on', {'closure': 'slip-on'}, 'Non-slip rain boots', 'stated'),
    ('pack type: one can or one bottle', {'packaging': 'one can'}, 'Cola', 'stated'),
    ('neckline: boat neck', {'collar': 'Boat neck'}, 'Sweater', 'stated'),
    ('upper: leather', {'material': 'rubber'}, 'Genuine leather ankle boot', 'stated'),
]
bad = 0
for need, facts, title, want in CASES:
    listing = L('p-x00001', 'Shelf', 100, {**facts, 'brand': 'Acme'})
    listing['title'] = title
    ep, store = LIB['episode'](m, client, [listing], [('item', 'Shelf', 1, [need])], budget=5000)
    ep.full['p-x00001'] = ep.rows['p-x00001']   # as if opened: silent_hold reads opened records
    got = 'silent' if ep.silent_on('p-x00001', need) else 'stated'
    ok = got == want
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {need!r:38} {facts} | title {title!r} -> {got} (want {want})")
print(f'passed {len(CASES) - bad} of {len(CASES)}')
