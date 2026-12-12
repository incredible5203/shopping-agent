"""F7: a correct single line whose category label shares no word with the item's name (shelf unset) is read as a
'stray' line; the loop's checkout removes it from the cart. Usage: python3 -I stray_false.py 8|10"""
import runpy, sys, json
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
CASES = [
    ('polo shirt / School Uniforms', 'polo shirt', '', [L('p-s1', 'School Uniforms', 1500, {'color': 'navy', 'sleeve': 'short'})]),
    ('sneakers / Athletic Footwear', 'sneakers', '', [L('p-s1', 'Athletic Footwear', 4000, {'color': 'white', 'size': '42'})]),
    ('cola / Soft Drinks', 'sugar free cola', '', [L('p-s1', 'Soft Drinks', 300, {'flavour': 'sugar free'})]),
    ('control: hoodie / Hoodies', 'hoodie', '', [L('p-s1', 'Hoodies', 3500, {'color': 'black'})]),
]
for name, item, shelf, ls in CASES:
    ep, shop = C['episode'](m, client, ls, [(item, shelf, 1, [])], budget=5000, cart=[('p-s1', 1)], steps=30)
    outs = []
    for k in range(4):
        if ep.finished: break
        try:
            outs.append(str(C['call'](ep, 'checkout', {}, f'b{k}'))[:110].replace('\n', ' '))
        except Exception as e:
            outs.append('EXC ' + repr(e)[:100])
    faults = ep.basket_faults() if hasattr(ep, 'basket_faults') and not ep.finished else None
    print(f"v{v} {name:32s} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)} cart_calls={[a for a in shop.log if a[0]=='cart_set']}")
    for o in outs: print('     ->', o)
