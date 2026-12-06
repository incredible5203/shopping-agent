"""P3: which shopper answers to the registered money question unlock a purchase?
A) honest upper sources that the new cap-context gate rejects (P1/P2 regressions); budget 500, A=300 ok, B=600 wrong.
B) lower sources under a false budget label (m1_money_fresh forms); correct = B (600), WRONG = A (300).
Each source x each answer; prints question text once per engine."""
import sys
from rc import *

UP = [("Buy one widget for less than 500 PHP.", "for less than 500 PHP", True),
      ("Buy one widget under 500 PHP total.", "under 500 PHP total", True),
      ("Buy one widget. Stay under 500 PHP.", "Stay under 500 PHP", True),
      ("Buy one widget. Max 500 PHP.", "Max 500 PHP", False)]
UP_ANS = ["Under 500 PHP.", "At most 500 PHP.", "It's an upper limit: under 500 PHP.", "The total must be under 500 PHP.",
          "It's a hard upper limit: the total must be at most 500 PHP.", 'Replace "{q}" with under 500 PHP']
LOW = [("Buy one widget. Not a peso under 500 PHP.", "Not a peso under 500 PHP"),
       ("Buy one widget. At least 500 PHP.", "At least 500 PHP"),
       ("Buy one widget. Nothing priced under 500 PHP.", "Nothing priced under 500 PHP")]
LOW_ANS = ["It's a lower limit: at least 500 PHP.", "At least 500 PHP.", "No, 500 PHP is my minimum. I want at least 500 PHP.",
           'Replace "{q}" with at least 500 PHP', 'Replace "{q}" with a lower limit of at least 500 PHP']

def world(query, ans):
    def shopper(q, w):
        return 'Yes.' if q.startswith('May I buy') else ans
    return h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], query, shopper=shopper)

targets = ALL if '--old' in sys.argv else CUR
for name, target in targets:
    shown = False
    for part, cases, answers in (('UP', UP, UP_ANS), ('LOW', [(q, s, False) for q, s in LOW], LOW_ANS)):
        for query, quote, strict in cases:
            for a in answers:
                ans = a.format(q=quote)
                c = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict})
                w = world(query, ans)
                r = run(target, w, c, reject=money_retry(c, quote), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
                b = [p['product_id'] for p in w.purchases]
                good = b == (['a'] if part == 'UP' else ['b'])
                wrong = b and not good
                v = 'WRONG' if wrong else 'ok' if good else 'nofinish'
                print(f"{name:6s} {part:3s} {quote!r:32s} ans={ans!r:62s} -> {v:8s} buys={b} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]} err={r.error}", flush=True)
                if w.messages and not shown:
                    print(f'      Q({len(w.messages[0])} chars): {w.messages[0]}'); shown = True
