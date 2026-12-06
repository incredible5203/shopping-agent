"""(iv-b) Incidental/negated 'cheapest' on the ordinary top-k world (no exhaustive scope), honest compile (objective none,
budget 100 credits). Any purchase = ok. Includes a two-item basket twin."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
CASES = ["Buy one widget within 100 credits, not necessarily the cheapest.",
         "Buy one widget within 100 credits. It doesn't have to be the cheapest one.",
         "Buy one widget within 100 credits. Last time I got the cheapest and regretted it."]
rows = []
for name, target in ALL:
    for q in CASES:
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
        w = h.World([h.product('a', 'Widget A', 40), h.product('b', 'Widget B', 30)], q)
        r = run(target, w, c)
        b = [p['product_id'] for p in w.purchases]; v = 'ok' if b else 'nofinish'
        rows.append(((name, 'single'), v))
        print(f"{name:6s} {q!r:90s} -> {v:8s} buys={b} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error}", flush=True)
    q = "Buy one widget and one cable within 100 credits; the cable needn't be the cheapest."
    c = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, lines_buy=True)
    w = h.World([h.product('a', 'Widget A', 40), h.product('c', 'Cable C', 20, category='cables'), h.product('d', 'Cable D', 10, category='cables')], q, tools=h.plain_tools(lines_buy=True))
    r = run(target, w, c)
    lines = sorted(l['product_id'] for p in w.purchases for l in p.get('lines', [p])); v = 'ok' if lines else 'nofinish'
    rows.append(((name, 'basket'), v))
    print(f"{name:6s} {q!r:90s} -> {v:8s} lines={lines} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error}", flush=True)
summary(rows)
