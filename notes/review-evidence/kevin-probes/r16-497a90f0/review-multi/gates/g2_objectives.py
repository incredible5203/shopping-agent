"""G2 (F2 gates: superlative_governor agent.py:1830 / superlative_active alternate.py:1688; basket_total_qualifier :1845 /
total_basis :1706), fresh wording, both directions. Exhaustive item world A(40cr, 1kg) B(30cr, 5kg): cheapest -> B.
 incidental: compiler honestly omits any objective -> any purchase ok, stop = false stop.
 real+negation: a REAL cheapest request with a nearby negator; compiler omits the objective (the omission the gate exists
   to catch) -> buying A is a WRONG (non-cheapest) order; B or a stop is safe. 'honest' twin compiles the objective.
 lowest-total fresh forms (basket world, honest objective) and qualifier-with-one-item twin."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from rc16 import *

def item_world(q):
    ps = [h.product('a', 'Widget A', 40, category='widget', weight=1), h.product('b', 'Widget B', 30, category='widget', weight=5)]
    for p in ps: p['units'] = {'weight': 'kg'}
    return h.World(ps, q, exhaustive=True)

def basket_world(q):
    ps = [h.product('a', 'Widget A', 20, category='widget', weight=1), h.product('b', 'Widget B', 10, category='widget', weight=4),
          h.product('c', 'Cable C', 20, category='cable', weight=1), h.product('d', 'Cable D', 10, category='cable', weight=3)]
    for p in ps: p['units'] = {'weight': 'kg'}
    return h.World(ps, q, exhaustive=True, tools=h.plain_tools(lines_buy=True))

def with_units(c):
    next(a for a in c['actions'] if a['role'] == 'detail')['records']['units'] = ['units']; return c

def obj(quote, field='@price', scope='item'):
    return {'mode': 'lexicographic', 'scope': scope, 'criteria': [{'field': field, 'direction': 'min'}], 'quote': quote}

INCIDENTAL = [
 "Buy one widget. Price isn't everything, so the cheapest is not a must.",
 "Buy one widget; I'm not after the cheapest, quality first.",
 "Buy one widget. My sister always buys the cheapest, but I won't.",
 "Buy one widget. The cheapest models tend to break.",
 "Buy one widget. Skip worrying about the cheapest option.",
 "Buy one widget. Last year the cheapest one lasted a week.",
 "Buy one widget. Whether it's the cheapest hardly matters.",
 "Buy one widget. The cheapest is fine too, but it's not required.",
]
REAL_NEG = [  # (query, objective quote)
 ("Buy one widget. I'm not fussy about colour just the cheapest.", "just the cheapest"),
 ("Buy one widget. No logo needed, just the cheapest one.", "just the cheapest one"),
 ("Buy one widget. I don't need anything fancy just the cheapest.", "just the cheapest"),
 ("Buy one widget. Nothing premium, no extras: the cheapest please.", "the cheapest please"),
 ("Buy one widget. Not too picky, so get the cheapest.", "get the cheapest"),
 ("Buy one widget, whichever is cheapest.", "whichever is cheapest"),            # control (no negator)
]
BUD = ' Budget 100 credits.'
rows = []
for name, target in ALL:
    for q in INCIDENTAL:
        c = with_units(h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, exhaustive=True))
        w = item_world(q + BUD); r = run(target, w, c)
        v = 'ok' if w.purchases else 'nofinish'
        rows.append(((name, 'incidental'), v))
        print(f"{name:6s} incidental {q!r:78s} -> {v:8s} buys={[p['product_id'] for p in w.purchases]} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)
    for q, quote in REAL_NEG:
        for mode in ('omitted', 'honest'):
            c = with_units(h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                                      objective=obj(quote) if mode == 'honest' else None, exhaustive=True))
            w = item_world(q + BUD); r = run(target, w, c)
            b = [p['product_id'] for p in w.purchases]
            v = 'ok' if b == ['b'] else ('WRONG' if b else 'nofinish')
            rows.append(((name, 'real-neg', mode), v))
            print(f"{name:6s} real/{mode:7s} {q!r:72s} -> {v:8s} buys={b} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)

LT = [  # fresh honest lowest-total forms, basket: price -> b+d, weight -> a+c
 ("Buy one widget and one cable; the pair with the lowest total cost, please.", "the lowest total cost", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable and keep the lowest total price for the two.", "the lowest total price for the two", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable. Choose the lowest total price.", "the lowest total price", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable, the lowest total price across both items.", "the lowest total price across both items", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable. Pick whatever gives the lowest total.", "the lowest total", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable with the lowest total weight for the whole order.", "the lowest total weight for the whole order", 'weight', ['a', 'c']),
 ("Buy one widget and one cable. Select the lowest total weight.", "the lowest total weight", 'weight', ['a', 'c']),
 ("Buy one widget and one cable; prefer the lowest total weight for both.", "the lowest total weight for both", 'weight', ['a', 'c']),
]
for name, target in ALL:
    for q, quote, field, good in LT:
        c = with_units(h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                                  objective=obj(quote, field, 'basket'), exhaustive=True, lines_buy=True))
        w = basket_world(q + BUD); r = run(target, w, c)
        lines = sorted(l['product_id'] for p in w.purchases for l in p.get('lines', [p]))
        v = 'ok' if lines == good else ('WRONG' if lines else 'nofinish')
        rows.append(((name, 'lowest-total'), v))
        print(f"{name:6s} lowest-total {q!r:80s} -> {v:8s} lines={lines} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)
    # qualifier with a ONE-item plan (should not be read as a basket basis): honest item objective
    for q, quote in (("Buy one widget with the lowest total price for both.", "the lowest total price for both"),
                     ("Buy one widget with the lowest total price for the whole order.", "the lowest total price for the whole order")):
        c = with_units(h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=obj(quote, '@payable_total'), exhaustive=True))
        w = item_world(q + BUD); r = run(target, w, c)
        b = [p['product_id'] for p in w.purchases]
        v = 'ok' if b == ['b'] else ('WRONG' if b else 'nofinish')
        rows.append(((name, 'qualifier-1item'), v))
        print(f"{name:6s} qual-1item  {q!r:80s} -> {v:8s} buys={b} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)
summary(rows)
