"""Benefit side, field-wide: every FAILED placed order (all harvested agents) at its final checkout state. Where v12's gate
holds a line under RS1 (revealed requirements), what does v12's own ruled_hold do with room (20 steps)? A swap whose
result is a basket of field-accepted listings only is a potential gain (upper bound: the failure may have other causes)."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
RACE = int(sys.argv[1])
SRC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/'
NE = pickle.load(open('needs51.pkl' if RACE == 51 else SRC + f'r2-replay/needs{RACE}.pkl', 'rb'))
EPS = pickle.load(open('eps51.pkl' if RACE == 51 else SRC + f'rc3-data/eps{RACE}.pkl', 'rb'))
ACC = collections.defaultdict(set); FAILORD = collections.defaultdict(set)
for e in EPS:
    b = e['body']
    if not b or b['termination_code'] != 'placed_order': continue
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: continue
    (ACC if b['passed'] else FAILORD)[b['task_id']] |= set(E.cart_at(calls, k))
V = None
def init():
    global V
    V = E.Version('v12')
def klass(t, i): return 'accepted' if i in ACC[t] else 'failed-only' if i in FAILORD[t] else 'never ordered'
def work(e):
    b = e['body']; t = b['task_id']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return None
    cart = E.cart_at(calls, k)
    if not cart: return None
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = list(dict.fromkeys(secs.values()))
    items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(NE[t]['RS1'].get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, k, items, keys=keys)
    E.set_cart(ep, cart, 0)
    rl = E.safe(ep.ruled_lines, None, True)
    if not isinstance(rl, list) or not rl: return ('not held', None)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart); ep.max_steps = ep.step + 20
    before = {i: q for i, q in store.cart.items() if q}
    txt = E.safe(ep.ruled_hold)
    after = {i: q for i, q in store.cart.items() if q}
    held = [(x[0], x[2], klass(t, x[0])) for x in rl]
    if store.ended: return ('declined', (t, e['agent'], held))
    if before != after:
        new = [i for i in after if i not in before]
        allacc = all(i in ACC[t] for i in after)
        return ('swap->' + '/'.join(klass(t, i) for i in new) + (' (whole basket accepted)' if allacc else ''), (t, e['agent'], held, new))
    return ('hold note', (t, e['agent'], held))
if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and not e['body']['passed'] and e['body']['termination_code'] == 'placed_order']
    c = collections.Counter(); ex = collections.defaultdict(list)
    with Pool(14, initializer=init) as pool:
        for res in pool.imap_unordered(work, todo, chunksize=4):
            if res is None: c['no rebuildable cart'] += 1; continue
            c[res[0]] += 1
            if res[1]: ex[res[0]].append(res[1])
    print('race', RACE, 'failed placed orders', len(todo), dict(c))
    for k, v in ex.items():
        if 'accepted' in k:
            for x in v: print('   ', k, x)
