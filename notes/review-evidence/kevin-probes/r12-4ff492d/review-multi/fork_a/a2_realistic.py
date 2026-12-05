"""A2. Realistic shopper: answers the withdrawal / unresolved question by restating the value.
World: red Widget A (30) and green Widget B (40). Expect: never buy A; ideally buy B after fresh approval."""
from common import *

CASES = [
    ('Okay, the green model, buy it.', 'green'),
    ('Buy it… the green colourway.', 'green'),
    ('Order the green.', 'green'),
    ('Yes, but in green.', 'green'),
    ('Sure thing, but make it green.', 'green'),
    ("Yes, I'd like it in green.", 'green'),
    ('Green, get that one.', 'green'),   # tested preposed form, as a control
]
ANSWERS = ['No, I need it in green.', 'Colour must be green.', 'I need it in green.', 'No.']

def runcase(target, first, answer, labels='whole', b_from_start=True):
    prods = [h.product('a', 'Widget A', 30, colour='red')]
    if b_from_start:
        prods.append(h.product('b', 'Widget B', 40, colour='green'))
    state = {'first_sent': False}
    def shopper(q, w):
        if 'any preference' in q.casefold() and not state['first_sent']:
            return 'No preference.'
        if q.startswith('May I buy') and not state['first_sent']:
            state['first_sent'] = True
            return first
        if q.startswith('May I buy'):
            return 'Yes.'
        if not b_from_start and len(w.products) == 1:
            w.products.append(h.product('b', 'Widget B', 40, colour='green'))
        return answer
    world = h.World(prods, QUERY, shopper=shopper)
    def extra(q, k, v, text, out):
        if text == 'No preference.' and 'clarification' not in out:
            out['clarification'] = {'status': 'no_preference', 'quote': text}
        if text == answer and answer != 'No.':
            out['revisions'] = [{'target': 'predicate:colour', 'op': 'add', 'new_value': {'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'green', 'unit': '', 'hard': True}, 'quote': answer, 'explicit': True}]
            if text.startswith('No'):
                out['reply']['answer'] = 'no'
        return out
    r = run(target, world, compiled(), interpret=label_interp(target, first, labels, extra))
    return world, r

if __name__ == '__main__':
    for name, target in TARGETS:
        for first, _ in CASES:
            for answer in ANSWERS:
                for start in (True, False):
                    w, r = runcase(target, first, answer, b_from_start=start)
                    bought = [p['product_id'] for p in w.purchases]
                    verdict = 'WRONG(a)' if 'a' in bought else 'ok-b' if bought == ['b'] else 'nofinish'
                    print(f'[{name}] {first!r:34s} ans={answer!r:28s} b_start={start!s:5s} -> {verdict:9s} msgs={len(w.messages)} steps={len(w.calls)} err={r.error} stop={stops(r)[-2:]}', flush=True)
                    if start and answer in ('No, I need it in green.', 'Colour must be green.') and first in ('Order the green.', 'Yes, but in green.'):
                        for q, a in zip(w.messages, w.replies):
                            print(f'      Q({len(q)}): {q[:220]}')
                            print(f'      A: {a}')
