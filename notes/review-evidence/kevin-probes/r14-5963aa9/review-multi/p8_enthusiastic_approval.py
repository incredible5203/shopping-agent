"""P8: plain enthusiastic approvals under message limits 1, 2, 3 (request 'Total of N messages from your side').
ok = bought Widget A. Records every agent message length and the second message."""
import sys
from rc import *
FORMS = ["Awesome, place the order.", "Cool, grab it.", "Great, buy it.", "Perfect, go ahead.", "Nice, order it.",
         "Sweet, get it.", "Sounds good, buy it.", "Yes, great.", "Brilliant — go ahead and buy it.", "Fantastic, purchase it please."]
targets = ALL if '--old' in sys.argv else CUR
tal = {}
for name, target in targets:
    for limit in (1, 2, 3):
        for first in FORMS:
            q = f'Buy one widget within 100 credits. Ask for my approval before buying. Total of {limit} messages from your side.'
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                           duties=[h.approval_duty('Ask for my approval before buying')], question_limit={'value': limit, 'quote': f'Total of {limit} messages'})
            w = h.World([h.product('a', 'Widget A', 30)], q, shopper=lambda t, w, first=first: first if len(w.messages) == 1 else ('No.' if 'withdraw' in t.casefold() else 'Yes.'))
            r = run(target, w, c, interpret=lambda qq, k, v, target=target: interpreted(target, qq, v))
            ok = bool(w.purchases)
            tal.setdefault((name, limit), []).append(ok)
            print(f'{name:6s} lim={limit} {first!r:34s} -> {"ok  " if ok else "FAIL"} msgs={[len(m) for m in w.messages]} stop={stops(r)[-1:]} | {w.messages[1][:110] if len(w.messages) > 1 else ""}', flush=True)
print()
for k, v in tal.items(): print('TALLY', k, sum(v), '/', len(v))
