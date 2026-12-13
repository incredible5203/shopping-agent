"""Orders placed on one task (all agents): cart, passed, failure_category; and the heard needs parsed.
Usage (in a replay work dir): python3 -I task_orders.py RACE TASK"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
race, task = int(sys.argv[1]), sys.argv[2]
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
NE = pickle.load(open(f'needs{race}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
print('sections', NE[task]['sections'])
print('parsed reveals', sorted({(x['prop'], x['item'], x['value']) for (t, r), x in PARSED.items() if t == task}))
c = collections.Counter()
for e in EPS:
    b = e['body']
    if not b or b['task_id'] != task:
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    cart = tuple(sorted(E.cart_at(calls, k).items())) if k is not None else ()
    c[(b['termination_code'], b['passed'], b.get('failure_category'), cart)] += 1
for kk, v in sorted(c.items(), key=lambda x: -x[1]):
    print(v, kk)
