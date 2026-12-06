"""P11: thousands separators / decimals in honest upper budgets. Widget A at 60% of the limit; honest budget,
quote = clause; on repair adds money_uncertainty; shopper answers money questions 'It's a hard upper limit: at most N PHP.'"""
import sys
from rc import *
CASES = [("Buy one widget under 1,299 PHP.", "under 1,299 PHP", 1299, True), ("Buy one widget under 1299 PHP.", "under 1299 PHP", 1299, True),
         ("Buy one widget, at most 12,599.00 PHP.", "at most 12,599.00 PHP", 12599, False), ("Buy one widget, at most 12599 PHP.", "at most 12599 PHP", 12599, False),
         ("Buy one widget, at most 12,599 PHP.", "at most 12,599 PHP", 12599, False), ("Buy one widget within 2,500 PHP.", "within 2,500 PHP", 2500, False),
         ("Buy one widget within 2500 PHP.", "within 2500 PHP", 2500, False), ("Buy one widget for no more than 1,000 PHP.", "no more than 1,000 PHP", 1000, False),
         ("Buy one widget. Budget: 1,500 PHP.", "Budget: 1,500 PHP", 1500, False), ("Buy one widget. Budget: 1500 PHP.", "Budget: 1500 PHP", 1500, False),
         ("Buy one widget at or below 459.00 PHP.", "at or below 459.00 PHP", 459, False), ("Buy one widget at or below 459 PHP.", "at or below 459 PHP", 459, False)]
targets = ALL if '--old' in sys.argv else CUR
tal = {}
for name, target in targets:
    for query, quote, value, strict in CASES:
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': value, 'unit': 'PHP', 'quote': quote, 'strict': strict})
        w = h.World([h.product('a', 'Widget A', round(value * 0.6), currency='PHP')], query, shopper=lambda q, w, v=value: f"It's a hard upper limit: at most {v} PHP.")
        r = run(target, w, c, reject=money_retry(c, quote))
        ok = bool(w.purchases)
        tal.setdefault(name, []).append(ok)
        print(f'{name:6s} {query!r:46s} -> {"ok  " if ok else "FAIL"} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]}', flush=True)
for k, v in tal.items(): print('TALLY', k, sum(v), '/', len(v))
