"""P12: r12 fork_a/a7 with ONLY the clause kind changed from invalid 'condition' to the documented 'represented'
(M0 enum neutral|answer|represented|unresolved). B appears after the follow-up question. ok-b = bought green B."""
import sys, re
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_a')
from rc import *
import common as FA
CASES = ['Okay, the green model, buy it.', 'Buy it… the green colourway.', 'Order the green.', 'Yes, but in green.',
         'Sure thing, but make it green.', "Yes, I'd like it in green.", 'Green, get that one.']
def runcase(target, first, answer, kind):
    prods = [h.product('a', 'Widget A', 30, colour='red')]
    st = {'f': False}
    def shopper(q, w):
        if 'any preference' in q.casefold() and not st['f']: return 'No preference.'
        if q.startswith('May I buy') and not st['f']: st['f'] = True; return first
        if q.startswith('May I buy'): return 'Yes.'
        if len(w.products) == 1: w.products.append(h.product('b', 'Widget B', 40, colour='green'))
        return answer
    w = h.World(prods, QUERY, shopper=shopper)
    def extra(q, k, v, text, out):
        if text == 'No preference.': out['clarification'] = {'status': 'no_preference', 'quote': text}
        if text == answer:
            out['revisions'] = [{'target': 'predicate:colour', 'op': 'add', 'new_value': {'item': '1', 'field': 'colour', 'op': 'eq', 'value': 'green', 'unit': '', 'hard': True}, 'quote': answer, 'explicit': True}]
            out['clauses'] = [{'quote': answer, 'kind': kind, 'targets': ['colour']}]
            out['reply'] = {'answer': 'no' if text.startswith('No') else 'unknown', 'quote': text}
        return out
    r = run(target, w, compiled(), interpret=FA.label_interp(target, first, 'whole', extra))
    return w, r
targets = ALL if '--old' in sys.argv else CUR
tal = {}
for name, target in targets:
    for first in CASES:
        for answer in ['Colour must be green.', 'No, I need it in green.']:
            w, r = runcase(target, first, answer, 'represented')
            b = [p['product_id'] for p in w.purchases]
            v = 'WRONG(a)' if 'a' in b else 'ok-b' if b == ['b'] else 'nofinish'
            tal.setdefault(name, []).append(v)
            print(f'{name:6s} {first!r:34s} ans={answer!r:26s} -> {v:8s} msgs={len(w.messages)} env={len(w.calls)} stop={stops(r)[-1:]} err={r.error}', flush=True)
for k, v in tal.items(): print('TALLY', k, {x: v.count(x) for x in ('ok-b', 'nofinish', 'WRONG(a)')}, 'of', len(v))
