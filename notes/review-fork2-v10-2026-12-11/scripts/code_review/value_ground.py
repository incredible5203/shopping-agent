"""F6: which gate needs survive grounded_needs(by_value=True) for approval replies that state a real requirement."""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
m, client = LIB['load'](ROOT + '/forks/fork_2/agent_v10.py')
L = LIB['listing']
CASES = [
    ('Yes, but make it the 2-pack.', 'pack size: 2'),
    ('Yes, but make it the 2-pack.', 'pack size: 2 pack'),
    ('Yes, but make it the 2-pack.', 'pack size: 2-pack'),
    ('Yes, but make it the 2-pack.', 'pack type: multipack'),
    ('Go ahead as long as it is under 20 dollars.', 'price: at most 20 dollars'),
    ('Go ahead as long as it is under 20 dollars.', 'price: at most 2000 cents'),
    ('Go ahead as long as it is under 20 dollars.', 'price: under 20'),
    ('Go ahead as long as it is under twenty dollars.', 'price: at most 20 dollars'),
    ('Yes, the blue one please.', 'color: blue'),
    ('Yes, the blue one please.', 'colour: navy blue'),
    ('Yes, but in navy.', 'color: navy blue'),
    ('Yes, but I need the large one.', 'size: L'),
    ('Yes, but I need the large one.', 'size: large'),
    ('Yes, as long as it is wool.', 'material: wool'),
    ('Yes, as long as it is wool.', 'material: 100% wool'),
    ('Yes, but it has to be at least 1 litre.', 'capacity: at least 1000 ml'),
    ('Yes, but it has to be at least 1 litre.', 'capacity: at least 1 l'),
    ('Yes, but no more than 2 metres long.', 'length: at most 200 cm'),
    ('Fine, but it must be sugar-free.', 'flavour: sugar free'),
    ('Fine, but it must be sugar-free.', 'sugar content: no sugar'),
    ('OK, but only if it is the cotton one.', 'material: cotton'),
    ('Yes, but it has to be waterproof.', 'water resistance: waterproof'),
    ('Yes, but it has to be waterproof.', 'features: waterproof'),
    ('Yes, as long as it ships in a single can.', 'pack type: single'),
    ('Yes, the 12 pack, please.', 'pack size: 12'),
    ('Yes, the twelve pack please.', 'pack size: 12'),
    ('Yes, for a man.', 'gender: men'),
    ("Yes, it's for my son.", 'gender: boys'),
    ('Yes, size 10 please.', 'shoe size: 10'),
    ('Yes, size 10 please.', 'shoe size: US 10'),
]
ep, store = LIB['episode'](m, client, [L('p-1', 'Hoodies', 100, {'color': 'black'})], [('hoodie', 'Hoodies', 1, [])])
for reply, need in CASES:
    talk = [(0, 'Before I place the order: The basket holds 1 line, total 3500. Shall I go ahead?', reply)]
    out = ep.grounded_needs(talk, {'needs': [{'item': 1, 'need': need}]}, True)
    kept = bool(out.get('needs'))
    print(f"{'kept   ' if kept else 'DROPPED'} {need!r:36s} <- {reply!r}")
