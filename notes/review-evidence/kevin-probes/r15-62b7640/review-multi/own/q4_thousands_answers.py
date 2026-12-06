"""Q4 (r15): grouped-thousands budgets (always one money question) x fresh faithful natural answers.
Honest compile; answers restate the SAME relation (same strictness) as the source. ok = bought (item at 60% of cap)."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
SOURCES = [("Buy one widget, at most 12,599 PHP.", "at most 12,599 PHP", 12599, False,
            ["At most 12,599 PHP.", "Up to 12,599 PHP.", "12,599 PHP max.", "No more than 12,599 PHP.", "Yes, at most 12,599 PHP.", "12,599 PHP is the maximum.", "At most 12599 PHP, inclusive."]),
           ("Buy one widget under 1,299 PHP.", "under 1,299 PHP", 1299, True,
            ["Below 1,299 PHP.", "Less than 1,299 PHP, please.", "Under 1,299.", "Yes, under 1,299 PHP.", "Anything under 1,299 PHP.", "It must be under 1,299 PHP.", "Under 1299 PHP, strictly."]),
           ("Buy one widget within 2,500 PHP.", "within 2,500 PHP", 2500, False,
            ["Within 2,500 PHP.", "Up to 2,500 PHP.", "2,500 PHP or less.", "At most 2,500 PHP.", "Not over 2,500 PHP.", "Yes, 2,500 PHP max.", "2500 PHP or under."])]
targets = ALL if '--old' in sys.argv else NEW
rows = []
for name, target in targets:
    for query, quote, value, strict, answers in SOURCES:
        for a in answers:
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': value, 'unit': 'PHP', 'quote': quote, 'strict': strict})
            w = h.World([h.product('a', 'Widget A', round(value * 0.6), currency='PHP')], query, shopper=lambda q, w, a=a: 'Yes.' if q.startswith('May I buy') else a)
            r = run(target, w, c, reject=money_retry(c, quote))
            v = 'ok' if w.purchases == [{'product_id': 'a', 'quantity': 1}] else ('WRONG' if w.purchases else 'nofinish')
            rows.append((name, v))
            print(f'{name:6s} {query!r:40s} ans={a!r:34s} -> {v:8s} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error}', flush=True)
summary(rows)
