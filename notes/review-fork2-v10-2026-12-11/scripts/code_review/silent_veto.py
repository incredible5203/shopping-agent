"""F12: silent_check (no check verdict) on told needs the cart line meets. Any text returned is a veto (a hold in the loop).
Usage: python3 -I silent_veto.py"""
import runpy
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
m, client = LIB['load'](ROOT + '/forks/fork_2/agent_v10.py')
L = LIB['listing']
CASES = [
    ({'color': 'blue'}, 'color: not red'),
    ({'color': 'blue'}, 'color: anything but red'),
    ({'screen size': '55 inches'}, 'screen size: at least 50 inches'),
    ({'screen size': '55 inches'}, 'screen size: 50 inches or more'),
    ({'material': 'linen'}, 'material: cotton or linen'),
    ({'size': 'L'}, 'size: M or L'),
    ({'size': 'L'}, 'size: large'),
    ({'capacity': '1000 ml'}, 'capacity: 1 litre'),
    ({'shoe size': 'US 10'}, 'shoe size: 10'),
    ({'flavour': 'sugar-free'}, 'flavour: sugar free'),
    ({'pack size': '12'}, 'pack size: 12 cans'),
    ({'pack size': '12'}, 'pack size: at least 6'),
    ({'maximum download speed': '100-499 mbps'}, 'maximum download speed: at least 100 mbps'),
    ({'maximum download speed': '100-499 mbps'}, 'maximum download speed: 100-499 mbps'),
    ({'color': 'navy blue'}, 'color: blue'),
    ({'color': 'black/white'}, 'color: black'),
    ({'gender': 'men'}, 'gender: male'),
    ({'gender': 'unisex'}, 'gender: men'),
    ({'sleeve length': 'short sleeve'}, 'sleeve length: short'),
    ({'input voltage': '5v'}, 'input voltage: 5 V'),
    ({'width': '120 cm'}, 'width: at most 150 cm'),
    ({'weight': '2 kg'}, 'weight: under 3 kg'),
]
for facts, need in CASES:
    ls = [L('p-1', 'Hoodies', 1000, {**facts, 'brand': 'Acme'})]
    ep, store = LIB['episode'](m, client, ls, [('hoodie', 'Hoodies', 1, [])], cart=[('p-1', 1)])
    ep.items[0].told.append(need)
    out = ep.silent_check()
    print(f"{'VETO' if out else 'ok  '} line {facts} told {need!r}")
print('-- controls (should veto)')
for facts, need in [({'color': 'red'}, 'color: blue'), ({'material': 'cotton'}, 'material: wool')]:
    ls = [L('p-1', 'Hoodies', 1000, {**facts, 'brand': 'Acme'})]
    ep, store = LIB['episode'](m, client, ls, [('hoodie', 'Hoodies', 1, [])], cart=[('p-1', 1)])
    ep.items[0].told.append(need)
    print(f"{'VETO' if ep.silent_check() else 'ok  '} line {facts} told {need!r}")
