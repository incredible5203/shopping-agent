"""Final carts of passing and failing placed orders for given tasks (race replay data). python3 -I task_carts.py RACE TASK..."""
import sys
sys.dont_write_bytecode = True
import collections, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
race = int(sys.argv[1])
EPS = pickle.load(open(f'eps{race}.pkl', 'rb'))
for t in sys.argv[2:]:
    c = collections.Counter()
    for e in EPS:
        b = e['body']
        if not b or b['task_id'] != t:
            continue
        if b['termination_code'] != 'placed_order':
            c[('not placed', b['termination_code'], b['passed'])] += 1
            continue
        calls = E.calls_of(b); k = E.final_buy(calls)
        cart = tuple(sorted(E.cart_at(calls, k).items())) if k is not None else None
        c[('placed', cart, b['passed'])] += 1
    print(t)
    for k2, v in sorted(c.items(), key=lambda x: -x[1]):
        print('   ', v, k2)
