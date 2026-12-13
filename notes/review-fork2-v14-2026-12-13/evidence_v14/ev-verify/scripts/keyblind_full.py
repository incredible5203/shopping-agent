"""EV-6, full path: the real Loom of v13 and v14 (checks/finish.py harness, no model, no network). A cart line whose
facts lack the need's property but carry another fact with the same value; a second read listing states the property.
Calls need_holds, silent_on and silent_hold itself, and reports whether the line is moved."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as F
P = {'v13': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v13.py', 'v14': '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'}
CASES = [
    ('waterproof: yes', {'bluetooth': 'yes', 'color': 'black'}, {'waterproof': 'yes', 'color': 'black'}),
    ('hood: no', {'pockets': 'no', 'fit': 'regular'}, {'hood': 'no', 'fit': 'regular'}),
    ('heel height: low', {'shaft height': 'low', 'closure': 'zip'}, {'heel height': 'low', 'closure': 'zip'}),
    ('lining: polyester', {'material': 'cotton', 'pocket lining': 'polyester'}, {'lining': 'polyester', 'material': 'cotton'}),
    ('light effects: flashing', {'light_features': 'flashing', 'power': 'battery'}, {'light effects': 'flashing', 'power': 'battery'}),
    ('sleeve length: not short', {'sleeve': 'short', 'fit': 'slim'}, {'sleeve length': 'long', 'fit': 'slim'}),
    ('color: black', {'sole': 'black', 'upper': 'white'}, {'color': 'black', 'upper': 'black'}),
    ('material: leather', {'strap': 'leather', 'body': 'canvas'}, {'material': 'leather', 'strap': 'leather'}),
    ('wattage: 60', {'pack count': '60', 'color': 'white'}, {'wattage': '60', 'color': 'white'}),
]
for name in ('v13', 'v14'):
    m, client = F.load(P[name])
    for need, facts_a, facts_b in CASES:
        a = F.listing('p-a00001', 'Gear', 1000, facts_a)
        b = F.listing('p-b00002', 'Gear', 1200, facts_b)
        ep, store = F.episode(m, client, [a, b], [('gear', 'Gear', 1, [need])], steps=40, cart={'p-a00001': 1})
        store.cart = {'p-a00001': 1}
        nh = ep.need_holds('p-a00001', need, True)
        so = ep.silent_on('p-a00001', need)
        txt = ep.silent_hold()
        moved = store.cart.get('p-b00002', 0) > 0
        print(f'{name} {need!r:28} need_holds={nh!s:5} silent_on={so!s:5} silent_hold acts={bool(txt)!s:5} moved_to_stating_listing={moved}')
