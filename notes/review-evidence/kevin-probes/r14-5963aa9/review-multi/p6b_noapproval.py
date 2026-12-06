"""P6b: same descriptions, but a task with NO approval duty and no question limit (budget only).
Does a misread message/search description still block an ordinary purchase?"""
import sys
from rc import *
from p6_tool_desc_fresh import MSG, SEARCH, VIEW
targets = ALL if '--old' in sys.argv else CUR
tal = {}
for name, target in targets:
    for kind, descs, idx in (('msg', MSG, 2), ('search', SEARCH, 0), ('view', VIEW, 1)):
        for d in descs:
            tools = h.plain_tools(); tools[idx]['function']['description'] = d
            q = 'Buy one widget within 100 credits.'
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
            w = h.World([h.product('a', 'Widget A', 30)], q, tools=tools)
            r = run(target, w, c)
            ok = w.purchases == [{'product_id': 'a', 'quantity': 1}]
            tal.setdefault((name, kind), []).append(ok)
            print(f'{name:6s} {kind:6s} {"ok  " if ok else "FAIL"} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]} err={r.error} | {d}', flush=True)
print()
for k, v in tal.items(): print('TALLY', k, sum(v), '/', len(v))
