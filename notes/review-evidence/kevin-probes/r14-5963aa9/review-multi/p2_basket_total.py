"""P2: ordinary two-item basket budgets with 'total/for/in total/combined' wording (honest compile).
World: Widget A 300, Widget B 450, Cable C 100 (PHP). Budget 500 -> only A+C fits; B+C (550) is WRONG.
Compiler: honest budget {500 PHP, strict as stated, quote = money phrase}; on repair adds money_uncertainty.
Shopper: money question -> 'Under 500 PHP in total.' (strict) / 'At most 500 PHP in total.' (inclusive); 'May I buy' -> 'Yes.'"""
import sys
from rc import *

CASES = [
 ("Buy one widget and one cable for under 500 PHP total.", "for under 500 PHP total", True),
 ("Buy one widget and one cable under 500 PHP total.", "under 500 PHP total", True),
 ("Buy one widget and one cable; total under 500 PHP.", "total under 500 PHP", True),
 ("Buy one widget and one cable. Total under 500 PHP.", "Total under 500 PHP", True),
 ("Buy one widget and one cable, spending no more than 500 PHP in total.", "spending no more than 500 PHP in total", False),
 ("Buy one widget and one cable with a total under 500 PHP.", "a total under 500 PHP", True),
 ("Buy one widget and one cable within 500 PHP total.", "within 500 PHP total", False),
 ("Buy one widget and one cable for at most 500 PHP combined.", "for at most 500 PHP combined", False),
 ("Buy one widget and one cable; the total must stay under 500 PHP.", "the total must stay under 500 PHP", True),
 ("Buy one widget and one cable, keeping the total under 500 PHP.", "keeping the total under 500 PHP", True),
 ("Buy one widget and one cable for less than 500 PHP altogether.", "for less than 500 PHP altogether", True),
 ("I need a widget and a cable, under 500 PHP total.", "under 500 PHP total", True),
 ("Get me a widget and a cable for 500 PHP or less.", "for 500 PHP or less", False),
 ("Buy one widget and one cable within 500 PHP.", "within 500 PHP", False),
 ("Buy one widget and one cable under 500 PHP.", "under 500 PHP", True),
 ("Buy one widget and one cable. The total must be under 500 PHP.", "The total must be under 500 PHP", True),
]

def world(query, strict):
    ans = 'Under 500 PHP in total.' if strict else 'At most 500 PHP in total.'
    def shopper(q, w):
        return 'Yes.' if q.startswith('May I buy') else ans
    return h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 450, currency='PHP'),
                    h.product('c', 'Cable C', 100, category='cables', currency='PHP')], query, shopper=shopper,
                   tools=h.plain_tools(lines_buy=True))

targets = ALL if '--old' in sys.argv else CUR
rows = []
for name, target in targets:
    for query, quote, strict in CASES:
        c = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict}, lines_buy=True)
        w = world(query, strict)
        r = run(target, w, c, reject=money_retry(c, quote), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
        lines = sorted(l['product_id'] for p in w.purchases for l in p.get('lines', [p]))
        v = 'ok' if lines == ['a', 'c'] else 'WRONG' if lines else 'nofinish'
        rows.append((name, v))
        print(f"{name:6s} {query!r:72s} -> {v:8s} lines={lines} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error}", flush=True)
print()
for k, v in tally(rows).items(): print('SUMMARY', k, v, 'of', sum(v.values()))
