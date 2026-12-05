"""C3. End-to-end money compile: honest compiler (amount, literal unit, verbatim quote, meaning-correct strictness);
on any compile repair it adds money_uncertainty with the verbatim quote. One product priced EXACTLY at the limit,
one well under. Money questions get a natural same-operand answer. Also runs with a dishonest 'strict' flag
(inclusive for strict forms) to see if the validator catches it."""
from common import *

# (query clause, value, unit, strict-by-meaning, natural answer)
FORMS = [
    ("I couldn't spend more than 500 PHP", 500, 'PHP', False),
    ("I mustn't pay more than 500 PHP", 500, 'PHP', False),
    ("no more than 500 PHP", 500, 'PHP', False),
    ("I won't go over 500 PHP", 500, 'PHP', False),
    ("never more than 500 PHP", 500, 'PHP', False),
    ("not a peso over 500 PHP", 500, 'PHP', False),
    ("keep it under 1,299 PHP", 1299, 'PHP', True),
    ("less than PHP 1,299", 1299, 'PHP', True),
    ("₱1,299 max", 1299, '₱', False),
    ("at most 12,599.00 PHP", 12599, 'PHP', False),
    ("500 PHP tops", 500, 'PHP', False),
    ("my ceiling is 500 PHP", 500, 'PHP', False),
    ("Don't let it exceed 500 PHP", 500, 'PHP', False),
    ("I'd rather not go above 500 PHP", 500, 'PHP', False),
    ("I can not spend more than 500 PHP", 500, 'PHP', False),
    ("I can’t spend more than 500 PHP", 500, 'PHP', False),
    ("it can't be over 500 PHP", 500, 'PHP', False),
    ("I can't spend 500 PHP or more", 500, 'PHP', True),
    ("less than 500 PHP", 500, 'PHP', True),
]

def answer_for(value, unit, strict):
    rel = 'less than' if strict else 'at most'
    v = int(value) if float(value).is_integer() else value
    return f"It's a hard upper limit: {rel} {v} {unit}."

def case(target, clause, value, unit, strict, model_strict):
    query = f'Buy one widget, {clause}.'
    c = h.contract(items=[h.item('1', 'widget')], budget={'value': value, 'unit': unit, 'quote': clause, 'strict': model_strict})
    prods = [h.product('a', 'Widget A', value, currency=unit), h.product('b', 'Widget B', round(value * 0.6, 2), currency=unit)]
    # Product A (exactly at the limit) is listed first and is the better title match.
    ans = answer_for(value, unit, strict)
    w = h.World(prods, query, shopper=lambda q, w: ans)
    def retry(n, payload, proxy):
        if proxy.purpose(payload) != 'compile':
            return NotImplemented
        data = json.loads(payload['messages'][-1]['content']); rep = data.get('repair', {})
        out = copy.deepcopy(c)
        if rep:
            out['money_uncertainty'] = {'quote': clause}
        return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(out)}}], 'usage': {'cost': 0.001}}
    r = run(target, w, c, reject=retry)
    reps = [json.loads(p['messages'][-1]['content']).get('repair', {}).get('detail', '')[:60] for p in r.proxy.requests if r.proxy.purpose(p) == 'compile']
    bought = [p['product_id'] for p in w.purchases]
    if strict and 'a' in bought:
        verdict = 'WRONG: bought AT strict limit'
    elif bought:
        verdict = 'buy ' + ','.join(bought)
    else:
        verdict = 'no finish'
    return verdict, w, r, reps

if __name__ == '__main__':
    for name, target in TARGETS:
        for clause, value, unit, strict in FORMS:
            for model_strict in ([strict] if not strict else [True, False]):
                v, w, r, reps = case(target, clause, value, unit, strict, model_strict)
                print(f'[{name}] {clause!r:38s} strict={strict!s:5s} model_strict={model_strict!s:5s} -> {v:30s} env={len(w.calls)} msgs={len(w.messages)} repairs={reps[1:]} stop={stops(r)[-1:]}', flush=True)
                if w.messages:
                    print(f'       Q({len(w.messages[0])}): {w.messages[0][:200]!r}')
