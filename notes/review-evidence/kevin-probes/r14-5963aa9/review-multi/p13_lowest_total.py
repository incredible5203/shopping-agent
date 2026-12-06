"""P13: new auto-objective for 'with the lowest total'. Plain top-k search (2 of k=10 rows returned, no total).
Compiler omits the objective (mode none) vs. compiles min @payable_total. A=40, B=30 credits (B cheapest)."""
import sys
from rc import *
OBJ = {'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'the lowest total'}
targets = ALL if '--old' in sys.argv else CUR
for name, target in targets:
    for q in ('Buy one widget with the lowest total within 100 credits.', 'Buy the cheapest widget within 100 credits.', 'Buy one widget with the lowest total weight within 100 credits.'):
        for objmode in ('omitted', 'compiled'):
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=OBJ if objmode == 'compiled' else None)
            w = h.World([h.product('a', 'Widget A', 40, weight=1), h.product('b', 'Widget B', 30, weight=5)], q)
            r = run(target, w, c)
            print(f'{name:6s} {q!r:66s} obj={objmode:8s} -> buys={[p["product_id"] for p in w.purchases]} env={len(w.calls)} stop={stops(r)[-1:]}', flush=True)
