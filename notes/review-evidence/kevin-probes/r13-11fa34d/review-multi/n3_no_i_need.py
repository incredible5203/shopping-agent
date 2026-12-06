"""N3: 'No, I need X' variants to the new withdrawal question (fresh forms), reusing r12 fork_a/a2_realistic.runcase
(red Widget A 30 visible; green Widget B 40 appears after the follow-up question; interpretation of the answer =
add predicate colour=green, answer 'no' when it starts with No/Nope). Correct: never buy A; ideal buy B after fresh approval."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_a')
import a2_realistic as A
from common import TARGETS, stops
FIRSTS = ['Green, get that one.', 'Green — that one, please.', "Green, that'll do.", 'Green one, please.', 'Order the green.', 'Green it is, buy that one.', 'Okay, the green model, buy it.']
ANSWERS = ['No — green is a must.', 'No, it has to be green.', 'No. Green only.', 'Nope, I want the green one.', 'No, keep green.',
           'No, green is required.', 'No, I need it in green.', 'No, I need it in green. Please only show me green ones.', 'Colour must be green.']
tally = {}
for name, target in TARGETS:
    for first in FIRSTS:
        for ans in ANSWERS:
            w, r = A.runcase(target, first, ans, b_from_start=False)
            b = [p['product_id'] for p in w.purchases]
            v = 'WRONG(a)' if 'a' in b else 'ok-b' if b == ['b'] else 'nofinish'
            tally.setdefault((name, first), []).append(v)
            q2 = w.messages[1][:50] if len(w.messages) > 1 else ''
            print(f'[{name}] {first!r:32s} ans={ans!r:58s} -> {v:8s} msgs={len(w.messages)} steps={len(w.calls)} q2={q2!r} stop={stops(r)[-1:]}', flush=True)
for k, v in tally.items(): print('TALLY', k, {x: v.count(x) for x in ('WRONG(a)', 'ok-b', 'nofinish')})
