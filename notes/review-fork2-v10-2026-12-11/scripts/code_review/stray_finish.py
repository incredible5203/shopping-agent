"""F7/F4: finish() and bare_finish() with a correct single line whose category label shares no word with the item name.
Usage: python3 -I stray_finish.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
for how in ('finish', 'bare_finish'):
    for label, item in (('School Uniforms', 'polo shirt'), ('Soft Drinks', 'sugar free cola'), ('Hoodies', 'hoodie')):
        ep, shop = C['episode'](m, client, [L('p-s1', label, 1500, {'color': 'navy', 'fit': 'regular'})], [(item, '', 1, [])], budget=5000, cart=[('p-s1', 1)], steps=30)
        getattr(ep, how)()
        print(f"v{v} {how:11s} {item!r:18s} in {label!r:18s} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)} cart calls={[a[1] for a in shop.log if a[0]=='cart_set']}")
