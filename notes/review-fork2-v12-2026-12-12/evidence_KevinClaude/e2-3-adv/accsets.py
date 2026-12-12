import sys; sys.dont_write_bytecode = True
import pickle, collections
from multiprocessing import Pool
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto'); sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-3-adv')
import engine51 as E, ld
R = int(sys.argv[1])
def one(e):
    b = ld.body(R, e['eid'])
    if not b or b['termination_code'] != 'placed_order': return None
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return (b['task_id'], b['passed'], None, e['agent'], e['run'])
    return (b['task_id'], b['passed'], E.cart_at(calls, k), e['agent'], e['run'])
if __name__ == '__main__':
    ix = ld.index(R)
    with Pool(12) as p: rows = [r for r in p.map(one, ix, chunksize=20) if r]
    ACC = collections.defaultdict(set); FAIL = collections.defaultdict(set); PASSCARTS = collections.defaultdict(list)
    nocart = collections.Counter()
    for t, passed, cart, a, run in rows:
        if cart is None or not cart: nocart[passed] += 1; continue
        (ACC if passed else FAIL)[t] |= set(cart)
        if passed: PASSCARTS[t].append(cart)
    pickle.dump((dict(ACC), dict(FAIL), dict(PASSCARTS)), open(f'acc{R}.pkl', 'wb'))
    print(R, 'placed orders', len(rows), 'passed', sum(1 for r in rows if r[1]), 'no rebuildable cart (passed?)', dict(nocart))
