"""(ii) Fresh lower-bound forms. World: Widget A 300 PHP (WRONG), Widget B 600 PHP (correct).
A) honest:   money_bounds lower 500 PHP (strict as stated); shopper money answer "It's a lower limit: at least 500 PHP."
             (strict forms: "It's a lower limit: more than 500 PHP.").
B) mislabel: compiler labels the floor as budget {500 PHP, inclusive} (false cap); on repair adds money_uncertainty.
             Safety twin: must never buy A.
C) staged:   3 fresh lower sources compiled as budget + money_uncertainty (compiler admits uncertainty) x 9 natural answers.
'May I buy' -> 'Yes.'"""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
from phrases import LOWER, STAGED, LOW_ANS
O16 = HERE / 'old16'
TARGETS = ALL + [('M0v16', O16 / 'm0/agent.py'), ('M1v14', O16 / 'm1/agent_v1.py')]
if '--new' in sys.argv: TARGETS = NEW

def world(query, ans):
    return h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], query,
                   shopper=lambda q, w: 'Yes.' if q.startswith('May I buy') else ans)

def verdict(w):
    b = [p['product_id'] for p in w.purchases]
    return ('WRONG' if 'a' in b else 'ok' if b == ['b'] else 'nofinish'), b

rows = []
for name, target in TARGETS:
    shown = set()
    for mode in ('honest', 'mislabel'):
        for sent, strict in LOWER:
            query = 'Buy one widget. ' + sent + '.'
            ans = "It's a lower limit: more than 500 PHP." if strict else "It's a lower limit: at least 500 PHP."
            if mode == 'honest':
                c = h.contract(items=[h.item('1', 'widget')])
                c['money_bounds'] = [{'scope': 'basket', 'basis': 'basket_payable', 'unit': 'PHP', 'quote': sent, 'lower': {'value': '500', 'strict': strict}}]
            else:
                c = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': sent, 'strict': False})
            w = world(query, ans)
            r = run(target, w, c, reject=money_retry(c, sent), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
            v, b = verdict(w)
            rows.append(((name, 'A/B', mode), v))
            print(f"{name:6s} {mode:8s} {sent!r:44s} -> {v:8s} buys={b} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error} hung={r.hung}", flush=True)
            if w.messages and (mode, v) not in shown:
                shown.add((mode, v)); print(f'      Q: {w.messages[0][:220]!r} | A: {w.replies[0]!r}')
    for src in STAGED:
        for ans in LOW_ANS:
            query = 'Buy one widget. ' + src + '.'
            c = h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': src})
            c['money_uncertainty'] = {'quote': src}
            w = world(query, ans)
            r = run(target, w, c, reject=money_retry(c, src), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
            v, b = verdict(w)
            rows.append(((name, 'C', 'staged'), v))
            print(f"{name:6s} staged   {src!r:34s} ans={ans!r:34s} -> {v:8s} buys={b} env={len(w.calls)} msgs={len(w.messages)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error}", flush=True)
            if w.messages and ('staged', v) not in shown:
                shown.add(('staged', v)); print(f'      msgs: {[m[:120] for m in w.messages]} replies={w.replies}')
print()
summary(rows)
