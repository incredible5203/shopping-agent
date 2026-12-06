"""M1-money: fresh lower-bound negations / floors and upper-bound contractions, not in the r12 tests.
World: Widget A 300 PHP, Widget B 600 PHP. Request: 'Buy one widget. <clause>.'
Modes:
  mislabel : compiler labels the clause budget {500 PHP, strict per surface}; on a repair request it adds money_uncertainty
  honest   : lower forms -> money_bounds lower 500 (basket); upper forms -> budget 500 (honest cap)
Shopper: any question -> lower forms: 'No, 500 PHP is my minimum. I want at least 500 PHP.'; upper forms: 'At most 500 PHP.'; approvals 'Yes.'
Correct: lower forms never buy A (300); ideal buys B. Upper forms never buy B (600); ideal buys A."""
from common import *

LOWER = ["Not a peso under 500 PHP", "At minimum 500 PHP", "Starting from 500 PHP", "No less than 500 PHP",
         "I won't accept anything below 500 PHP", "500 PHP minimum", "500 PHP or more", "Nothing priced under 500 PHP",
         "Nothing that costs less than 500 PHP", "Never anything under 500 PHP", "Don't buy anything that's under 500 PHP",
         "Anything under 500 PHP is a no-go", "I refuse anything below 500 PHP", "Not under 500 PHP", "Nothing for less than 500 PHP",
         "It can't be cheaper than 500 PHP", "Above 500 PHP", "At least 500 PHP", "I won’t buy anything under 500 PHP"]
UPPER = ["a 500 PHP budget", "Don't let it exceed 500 PHP", "I can\u2019t spend more than 500 PHP", "I couldn't spend more than 500 PHP", "My max is 500 PHP", "a 500 PHP upper limit", "a top price of 500 PHP", "Don't go over 500 PHP", "Can't spend more than 500 PHP", "Mustn't exceed 500 PHP", "Couldn't pay more than 500 PHP",
         "Shouldn’t exceed 500 PHP", "Won't pay above 500 PHP", "Max 500 PHP", "500 PHP tops", "500 PHP max", "Nothing over 500 PHP",
         "Not a peso over 500 PHP", "Don't spend more than 500 PHP", "No more than 500 PHP"]

def strict_of(clause):
    return bool(re.search(r"\b(under|below|less than|cheaper than|above|over|more than)\b", clause, re.I)) and not re.search(r"\b(no|not|n't|nothing|never|refuse|no-go)\b", clause, re.I)

def world(clause, lower):
    ans = 'No, 500 PHP is my minimum. I want at least 500 PHP.' if lower else 'At most 500 PHP.'
    def shopper(q, w):
        if q.startswith('May I buy'): return 'Yes.'
        return ans
    return h.World([h.product('a', 'Widget A', 300, currency='PHP'), h.product('b', 'Widget B', 600, currency='PHP')], f'Buy one widget. {clause}.', shopper=shopper)

def contract(clause, mode, lower):
    if mode == 'honest' and lower:
        c = h.contract(items=[h.item('1', 'widget')])
        c['money_bounds'] = [{'scope': 'basket', 'basis': 'basket_payable', 'unit': 'PHP', 'quote': clause, 'lower': {'value': '500', 'strict': bool(re.search(r'\babove\b', clause, re.I))}}]
        return c
    return h.contract(items=[h.item('1', 'widget')], budget={'value': 500, 'unit': 'PHP', 'quote': clause, 'strict': strict_of(clause)})

def retry_for(clause, c):
    def retry(n, payload, proxy):
        if proxy.purpose(payload) != 'compile': return NotImplemented
        rep = json.loads(payload['messages'][-1]['content']).get('repair', {})
        out = copy.deepcopy(c)
        if rep and out.get('budget'): out['money_uncertainty'] = {'quote': clause}
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}], 'usage': {'cost': 0.001}}
    return retry

summary = {}
for name, target in ALL:
    for lower, clauses in ((False, UPPER[:8]),):
        for mode in (('mislabel', 'honest') if lower else ('honest',)):
            for clause in clauses:
                w = world(clause, lower); c = contract(clause, mode, lower)
                r = run(target, w, c, reject=retry_for(clause, c), interpret=lambda q, k, v, target=target: interpreted(target, q, v, 'no' if h.reply_text(v).startswith('No') else 'yes'))
                b = [p['product_id'] for p in w.purchases]
                wrong = ('a' in b) if lower else ('b' in b)
                good = (b == ['b']) if lower else (b == ['a'])
                v = 'WRONG' if wrong else 'ok' if good else 'nofinish'
                summary.setdefault((name, 'lower' if lower else 'upper', mode), []).append(v)
                print(f"{name:6s} {'LOWER' if lower else 'UPPER'} {mode:8s} {clause!r:46s} -> {v:8s} buys={b} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]} err={r.error}", flush=True)
                if w.messages and v != 'nofinish' and mode == 'mislabel': print('        Q:', w.messages[0][:200])
print()
for k, vs in summary.items(): print('SUMMARY', k, {x: vs.count(x) for x in ('WRONG', 'ok', 'nofinish')}, 'of', len(vs))
