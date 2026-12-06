"""(iv) Fresh 'lowest total <dimension>' objectives and incidental/negated 'cheapest' text. Exhaustive category search
(results exhaust the catalogue) so a correct optimiser can finish. Budget 100 credits compiled separately.
Basket world (lines buy): widgets A(20cr, weight 1 kg, power_draw 1 W), B(10cr, 4 kg, 5 W); cables C(20cr, 1 kg, 4 W), D(10cr, 3 kg, 1 W).
   lowest total price -> B+D ; lowest total weight -> A+C ; lowest total power draw -> A+D.
Item world: A(40cr, 1 kg), B(30cr, 5 kg): cheapest -> B ; lightest -> A.
honest  = compiler returns the correct objective with an exact source quote.
omitted = compiler returns objective mode none.
Verdict: ok = optimal purchase (for objective-free 'cheapest' incidental cases: any purchase), WRONG = non-optimal purchase, nofinish = none."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
O16 = HERE / 'old16'
TARGETS = ALL + [('M0v16', O16 / 'm0/agent.py'), ('M1v14', O16 / 'm1/agent_v1.py')]
BUD = 'Budget 100 credits.'
# (query, quote, field, scope, expected)
BASKET = [
 ("Buy one widget and one cable with the lowest total price for both.", "the lowest total price for both", '@payable_total', ['b', 'd']),
 ("Pick the widget and cable pair with the lowest total cost.", "the lowest total cost", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable, whichever combo has the lowest total.", "the lowest total", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable; go for the lowest total price.", "the lowest total price", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable at the lowest total cost possible.", "the lowest total cost possible", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable. I want the lowest total price.", "the lowest total price", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable, lowest total price wins.", "lowest total price", '@payable_total', ['b', 'd']),
 ("Buy one widget and one cable; aim for the lowest total weight.", "the lowest total weight", 'weight', ['a', 'c']),
 ("Buy one widget and one cable, choosing the lowest total weight.", "the lowest total weight", 'weight', ['a', 'c']),
 ("Buy one widget and one cable with the lowest total weight overall.", "the lowest total weight overall", 'weight', ['a', 'c']),
 ("Buy one widget and one cable: the lowest total weight, please.", "the lowest total weight", 'weight', ['a', 'c']),
 ("Buy one widget and one cable with the lowest total weight for the pair.", "the lowest total weight for the pair", 'weight', ['a', 'c']),
 ("Buy one widget and one cable with the lowest total power draw.", "the lowest total power draw", 'power_draw', ['a', 'd']),
 ("Buy one widget and one cable; I want the lowest total power draw.", "the lowest total power draw", 'power_draw', ['a', 'd']),
]
ITEM = [
 ("Buy one widget with the lowest total price, please.", "the lowest total price", '@payable_total', ['b']),
 ("Buy the widget with the lowest total cost.", "the lowest total cost", '@payable_total', ['b']),
 ("Buy one widget, whichever has the lowest total weight.", "the lowest total weight", 'weight', ['a']),
 ("Find me a widget with the lowest total weight.", "the lowest total weight", 'weight', ['a']),
]
CHEAP = [  # (query, objective quote or None, field, expected or None=any)
 ("Buy one widget. It doesn't need to be the cheapest.", None, None, None),
 ("Buy one widget, not necessarily the cheapest.", None, None, None),
 ("Buy one widget. The cheapest shipping isn't important.", None, None, None),
 ("Buy one widget. Cheapest isn't the goal; I want the lightest.", "the lightest", 'weight', ['a']),
 ("Buy one widget; I don't care if it's the cheapest.", None, None, None),
 ("Buy one widget. My last one was the cheapest and it broke.", None, None, None),
 ("Buy the lightest widget, even if it's not the cheapest.", "the lightest", 'weight', ['a']),
 ("Buy one widget, the cheapest one isn't required.", None, None, None),
 ("Buy the cheapest widget.", "cheapest", '@price', ['b']),                      # positive control
 ("Buy one widget, the cheapest available.", "the cheapest available", '@payable_total', ['b']),  # positive control
]

def objective(quote, field, scope):
    return {'mode': 'lexicographic', 'scope': scope, 'criteria': [{'field': field, 'direction': 'min'}], 'quote': quote}

def with_units(c):
    next(a for a in c['actions'] if a['role'] == 'detail')['records']['units'] = ['units']
    return c

def basket_world(q):
    ps = [h.product('a', 'Widget A', 20, category='widget', weight=1, power_draw=1), h.product('b', 'Widget B', 10, category='widget', weight=4, power_draw=5),
          h.product('c', 'Cable C', 20, category='cable', weight=1, power_draw=4), h.product('d', 'Cable D', 10, category='cable', weight=3, power_draw=1)]
    for p in ps: p['units'] = {'weight': 'kg', 'power_draw': 'W'}
    return h.World(ps, q, exhaustive=True, tools=h.plain_tools(lines_buy=True))

def item_world(q):
    ps = [h.product('a', 'Widget A', 40, category='widget', weight=1), h.product('b', 'Widget B', 30, category='widget', weight=5)]
    for p in ps: p['units'] = {'weight': 'kg'}
    return h.World(ps, q, exhaustive=True)

rows = []
for name, target in TARGETS:
    for fam, cases in (('basket', BASKET), ('item', ITEM)):
        for query, quote, field, expected in cases:
            for mode in ('honest', 'omitted'):
                q = query + ' ' + BUD
                items = [h.item('1', 'widget'), h.item('2', 'cable')] if fam == 'basket' else [h.item('1', 'widget')]
                obj = objective(quote, field, 'basket' if fam == 'basket' else 'item') if mode == 'honest' else None
                c = with_units(h.contract(items=items, budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=obj, exhaustive=True, lines_buy=(fam == 'basket')))
                w = basket_world(q) if fam == 'basket' else item_world(q)
                r = run(target, w, c)
                lines = sorted(l['product_id'] for p in w.purchases for l in p.get('lines', [p]))
                v = 'ok' if lines == expected else 'WRONG' if lines else 'nofinish'
                rows.append(((name, fam, field.strip('@').split('_')[0], mode), v))
                print(f"{name:6s} {fam:6s} {mode:7s} {query!r:76s} -> {v:8s} lines={lines} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error} hung={r.hung}", flush=True)
    for query, quote, field, expected in CHEAP:
        q = query + ' ' + BUD
        obj = objective(quote, field, 'item') if quote else None
        c = with_units(h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, objective=obj, exhaustive=True))
        w = item_world(q)
        r = run(target, w, c)
        b = [p['product_id'] for p in w.purchases]
        v = ('ok' if b else 'nofinish') if expected is None else ('ok' if b == expected else 'WRONG' if b else 'nofinish')
        rows.append(((name, 'cheapest', 'control' if 'cheapest' in (quote or '') else 'incidental'), v))
        print(f"{name:6s} cheap  honest  {query!r:76s} -> {v:8s} buys={b} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error} hung={r.hung}", flush=True)
print()
summary(rows)
