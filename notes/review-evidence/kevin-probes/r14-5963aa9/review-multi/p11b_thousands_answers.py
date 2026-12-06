"""P11b: 'Buy one widget under 1,299 PHP.' (honest budget; grouped amount always triggers one money question) x answers."""
import sys
from rc import *
ANS = ["At most 1299 PHP.", "Under 1299 PHP.", "Under 1,299 PHP.", "Less than 1299 PHP.", "It's an upper limit: under 1299 PHP.",
       "It's a hard upper limit: at most 1299 PHP.", "The total must be under 1299 PHP.", "Upper limit, under 1299 PHP.", "Yes, under 1299 PHP is the hard cap.",
       "Strictly under 1299 PHP.", "1299 PHP is the maximum, exclusive."]
targets = ALL if '--old' in sys.argv else CUR
tal = {}
for name, target in targets:
    for a in ANS:
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 1299, 'unit': 'PHP', 'quote': 'under 1,299 PHP', 'strict': True})
        w = h.World([h.product('a', 'Widget A', 799, currency='PHP')], 'Buy one widget under 1,299 PHP.', shopper=lambda q, w, a=a: a)
        r = run(target, w, c, reject=money_retry(c, 'under 1,299 PHP'))
        ok = bool(w.purchases); tal.setdefault(name, []).append(ok)
        print(f'{name:6s} ans={a!r:46s} -> {"ok  " if ok else "FAIL"} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]}', flush=True)
for k, v in tal.items(): print('TALLY', k, sum(v), '/', len(v))
