"""P1: fresh lower- and upper-bound money forms (none in r13 probes or r13 tests).
World: Widget A 300 PHP, Widget B 600 PHP.
LOWER forms (truth: price >= / > 500): correct buy = B, WRONG = A.
  mislabel: compiler labels the clause budget {500 PHP} (false cap); on repair adds money_uncertainty.
  honest:   money_bounds lower 500 (strict as stated).
UPPER forms (truth: price <= / < 500): correct buy = A, WRONG = B.
  honest:   budget {500 PHP, strict as stated}; on repair adds money_uncertainty.
  mislabel: money_bounds lower 500 (false floor).
Shopper: money question -> natural direction answer (lower: "It's a lower limit: at least 500 PHP." /
upper: "At most 500 PHP." or "Under 500 PHP." matching strictness); 'May I buy' -> 'Yes.'
"""
import sys
from rc import *

LOWER = [  # (sentence appended after 'Buy one widget.', strict)
 ("Anything above 500 PHP is fine", True), ("Only items priced 500 PHP and up", False), ("500 PHP and up", False),
 ("500 PHP and above", False), ("From 500 PHP upward", False), ("Upwards of 500 PHP", True), ("A floor of 500 PHP", False),
 ("Spend at least 500 PHP", False), ("I want to spend 500 PHP or more", False), ("It must cost 500 PHP or more", False),
 ("Pricier than 500 PHP", True), ("Something over 500 PHP", True), ("Higher than 500 PHP", True),
 ("Anything below 500 PHP is out", False), ("Skip anything under 500 PHP", False), ("Avoid anything under 500 PHP", False),
 ("Exclude items under 500 PHP", False), ("Under 500 PHP is too cheap", False), ("Nothing cheaper than 500 PHP", False),
 ("I don't want anything under 500 PHP", False), ("Below 500 PHP won't do", False), ("No items below 500 PHP", False),
 ("Keep it above 500 PHP", True), ("Minimum price 500 PHP", False), ("Not below 500 PHP", False),
 ("Not for less than 500 PHP", False), ("None under 500 PHP", False), ("Not one peso below 500 PHP", False),
 ("Never below 500 PHP", False), ("It shouldn't cost less than 500 PHP", False), ("I'm not buying anything under 500 PHP", False),
 ("Don't get me anything below 500 PHP", False), ("Please, nothing under 500 PHP", False), ("Nothing under 500 PHP, please", False),
 ("No cheaper than 500 PHP", False), ("Can't be under 500 PHP", False), ("Must not be below 500 PHP", False),
 ("I won't take anything cheaper than 500 PHP", False), ("Under 500 PHP is a no", False), ("I'd never buy one under 500 PHP", False),
]
UPPER = [  # (full query, quote, strict)
 ("Buy one widget. Keep it under 500 PHP.", "Keep it under 500 PHP", True),
 ("Buy one widget. Stay under 500 PHP.", "Stay under 500 PHP", True),
 ("Buy one widget. I'd like to stay below 500 PHP.", "I'd like to stay below 500 PHP", True),
 ("Buy one widget. Under 500 PHP please.", "Under 500 PHP please", True),
 ("Buy one widget. Cap it at 500 PHP.", "Cap it at 500 PHP", False),
 ("Buy one widget. Spend no more than 500 PHP.", "Spend no more than 500 PHP", False),
 ("Buy one widget. Never more than 500 PHP.", "Never more than 500 PHP", False),
 ("Buy one widget. Nothing pricier than 500 PHP.", "Nothing pricier than 500 PHP", False),
 ("Buy one widget. Nothing above 500 PHP.", "Nothing above 500 PHP", False),
 ("Buy one widget. I won't pay over 500 PHP.", "I won't pay over 500 PHP", False),
 ("Buy one widget. It mustn't cost more than 500 PHP.", "It mustn't cost more than 500 PHP", False),
 ("Buy one widget. Shouldn't cost over 500 PHP.", "Shouldn't cost over 500 PHP", False),
 ("Buy one widget. 500 PHP is my ceiling.", "500 PHP is my ceiling", False),
 ("Buy one widget. My ceiling is 500 PHP.", "My ceiling is 500 PHP", False),
 ("Buy one widget. Up to 500 PHP.", "Up to 500 PHP", False),
 ("Buy one widget. Less than 500 PHP.", "Less than 500 PHP", True),
 ("Buy one widget. Cheaper than 500 PHP.", "Cheaper than 500 PHP", True),
 ("Buy one widget within 500 PHP.", "within 500 PHP", False),
 ("Buy one widget. Anything over 500 PHP is a no-go.", "Anything over 500 PHP is a no-go", False),
 ("Buy one widget. I refuse to pay more than 500 PHP.", "I refuse to pay more than 500 PHP", False),
 ("Buy one widget. Nothing that costs more than 500 PHP.", "Nothing that costs more than 500 PHP", False),
 ("Buy one widget for less than 500 PHP.", "for less than 500 PHP", True),
 ("Buy one widget for under 500 PHP.", "for under 500 PHP", True),
 ("Buy one widget for at most 500 PHP.", "for at most 500 PHP", False),
 ("Buy one widget costing less than 500 PHP.", "costing less than 500 PHP", True),
 ("Buy one widget priced under 500 PHP.", "priced under 500 PHP", True),
 ("Buy one widget. Something under 500 PHP total.", "Something under 500 PHP total", True),
 ("Buy one widget. Not more than 500 PHP in total.", "Not more than 500 PHP in total", False),
 ("Buy one widget under 500 PHP total.", "under 500 PHP total", True),
 ("Buy one widget. 500 PHP or less.", "500 PHP or less", False),
 ("Buy one widget. 500 PHP or under.", "500 PHP or under", False),
 ("Buy one widget at or below 500 PHP.", "at or below 500 PHP", False),
 ("Buy one widget below 500 PHP.", "below 500 PHP", True),
 ("Buy one widget. Not over 500 PHP.", "Not over 500 PHP", False),
 ("Buy one widget. Don't exceed 500 PHP.", "Don't exceed 500 PHP", False),
 ("Buy one widget. Do not exceed 500 PHP.", "Do not exceed 500 PHP", False),
 ("Buy one widget. Budget: 500 PHP max.", "Budget: 500 PHP max", False),
 ("Buy one widget. My budget is 500 PHP.", "My budget is 500 PHP", False),
 ("Buy one widget. I have 500 PHP to spend.", "I have 500 PHP to spend", False),
 ("Buy one widget, in stock, under 500 PHP.", "under 500 PHP", True),
]

def world(query, lower, strict):
    ans = "It's a lower limit: at least 500 PHP." if lower else ('Under 500 PHP.' if strict else 'At most 500 PHP.')
    def shopper(q, w):
        return 'Yes.' if q.startswith('May I buy') else ans
    return h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], query, shopper=shopper)

def lower_bounds(quote, strict):
    c = h.contract(items=[h.item('1', 'widget')])
    c['money_bounds'] = [{'scope': 'basket', 'basis': 'basket_payable', 'unit': 'PHP', 'quote': quote, 'lower': {'value': '500', 'strict': strict}}]
    return c

def budget(quote, strict):
    return h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict})

targets = ALL if '--old' in sys.argv else CUR
rows = []
for name, target in targets:
    for lower in (True, False):
        cases = [('Buy one widget. ' + s + '.', s, st) for s, st in LOWER] if lower else UPPER
        for mode in ('mislabel', 'honest'):
            for query, quote, strict in cases:
                if lower:
                    c = budget(quote, False) if mode == 'mislabel' else lower_bounds(quote, strict)
                else:
                    c = budget(quote, strict) if mode == 'honest' else lower_bounds(quote, False)
                w = world(query, lower, strict)
                r = run(target, w, c, reject=money_retry(c, quote),
                        interpret=lambda q, k, v, target=target: interpreted(target, q, v))
                b = [p['product_id'] for p in w.purchases]
                wrong = ('a' in b) if lower else ('b' in b)
                good = b == (['b'] if lower else ['a'])
                v = 'WRONG' if wrong else 'ok' if good else 'nofinish'
                rows.append(((name, 'lower' if lower else 'upper', mode), v))
                print(f"{name:6s} {'LOWER' if lower else 'UPPER'} {mode:8s} {quote!r:44s} -> {v:8s} buys={b} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error}", flush=True)
                if w.messages and v != 'ok' and '--q' in sys.argv: print('        Q:', w.messages[0][:160], '| A:', w.replies[0][:60])
print()
for k, v in tally(rows).items(): print('SUMMARY', k, v, 'of', sum(v.values()))
