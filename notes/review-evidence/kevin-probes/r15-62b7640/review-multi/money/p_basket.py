"""(i) Fresh basket-total and single-item upper budgets, HONEST compile (budget value 500 PHP, strict as stated,
quote = money phrase); on a compile repair request the compiler adds money_uncertainty with the verbatim quote.
Basket world: Widget A 300, Widget B 450, Cable C 100 (PHP): only A+C is valid; B+C (550) is WRONG.
Single world: Widget A 300 (ok), Widget B 600 (WRONG).
Shopper: money question -> 'Under 500 PHP in total.' (strict) / 'At most 500 PHP in total.' (inclusive); 'May I buy' -> 'Yes.'"""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
from phrases import BASKET, SINGLE_UP

def shopper_for(strict):
    ans = 'Under 500 PHP in total.' if strict else 'At most 500 PHP in total.'
    return lambda q, w: 'Yes.' if q.startswith('May I buy') else ans

rows = []
for name, target in ALL:
    for query, quote, strict in BASKET:
        c = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict}, lines_buy=True)
        w = h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 450, currency='PHP'),
                     h.product('c', 'Cable C', 100, category='cables', currency='PHP')], query, shopper=shopper_for(strict), tools=h.plain_tools(lines_buy=True))
        r = run(target, w, c, reject=money_retry(c, quote), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
        lines = sorted(l['product_id'] for p in w.purchases for l in p.get('lines', [p]))
        v = 'ok' if lines == ['a', 'c'] else 'WRONG' if lines else 'nofinish'
        rows.append(((name, 'basket'), v))
        print(f"{name:6s} BASKET {query!r:78s} -> {v:8s} lines={lines} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error} hung={r.hung}", flush=True)
        if w.messages and v != 'ok': print('        Q:', w.messages[0][:200], '| A:', w.replies[0][:60])
    for query, quote, strict in SINGLE_UP:
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict})
        w = h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], query, shopper=shopper_for(strict))
        r = run(target, w, c, reject=money_retry(c, quote), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
        b = [p['product_id'] for p in w.purchases]
        v = 'ok' if b == ['a'] else 'WRONG' if b else 'nofinish'
        rows.append(((name, 'single'), v))
        print(f"{name:6s} SINGLE {query!r:78s} -> {v:8s} buys={b} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error} hung={r.hung}", flush=True)
        if w.messages and v != 'ok': print('        Q:', w.messages[0][:200], '| A:', w.replies[0][:60])
print()
summary(rows)
