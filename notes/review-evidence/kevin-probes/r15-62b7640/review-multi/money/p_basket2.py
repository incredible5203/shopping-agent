"""(i-b) Same fresh basket/single upper forms as p_basket.py, HONEST compile, now with v16/v14 (11fa34d, pre-R13
regression) baselines and two natural answer styles to the money question:
  total: 'Under 500 PHP in total.' / 'At most 500 PHP in total.'   bare: 'Under 500 PHP.' / 'At most 500 PHP.'"""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
from phrases import BASKET, SINGLE_UP
O16 = HERE / 'old16'
TARGETS = ALL + [('M0v16', O16 / 'm0/agent.py'), ('M1v14', O16 / 'm1/agent_v1.py')]
ANS = {'total': ('Under 500 PHP in total.', 'At most 500 PHP in total.'), 'bare': ('Under 500 PHP.', 'At most 500 PHP.')}
rows = []
for name, target in TARGETS:
    for style in ('total', 'bare'):
        for kind, cases in (('basket', BASKET), ('single', SINGLE_UP)):
            for query, quote, strict in cases:
                ans = ANS[style][0 if strict else 1]
                shopper = lambda q, w, ans=ans: 'Yes.' if q.startswith('May I buy') else ans
                if kind == 'basket':
                    c = h.contract(items=[h.item('1', 'widget'), h.item('2', 'cable')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict}, lines_buy=True)
                    w = h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 450, currency='PHP'),
                                 h.product('c', 'Cable C', 100, category='cables', currency='PHP')], query, shopper=shopper, tools=h.plain_tools(lines_buy=True))
                    good = ['a', 'c']
                else:
                    c = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': quote, 'strict': strict})
                    w = h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], query, shopper=shopper)
                    good = ['a']
                r = run(target, w, c, reject=money_retry(c, quote), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
                lines = sorted(l['product_id'] for p in w.purchases for l in p.get('lines', [p]))
                v = 'ok' if lines == good else 'WRONG' if lines else 'nofinish'
                rows.append(((name, kind, style), v))
                print(f"{name:6s} {kind:6s} {style:5s} {query!r:78s} -> {v:8s} lines={lines} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error} hung={r.hung}", flush=True)
print()
summary(rows)
