"""Replay every field-accepted order of race 51 (passed placed_order episodes of all 24 harvested agents) through v12's
(and v8's, for an identity check) purchase gates at the episode's own final-checkout state, under RS1 (revealed) and
RS2 (+search-inferred). Same procedure as fork2-rca/r2-replay/run_all.py (races 49/50), engine extended for race 51."""
import sys; sys.dont_write_bytecode = True
import os, pickle, json, collections, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
VERS = ('v12', 'v8')
V = None
NE = pickle.load(open('needs51.pkl', 'rb'))

def init():
    global V
    V = {n: E.Version(n) for n in VERS}

def work(e):
    b = e['body']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None:
        return [], 'no successful buy call found'
    cart = E.cart_at(calls, k)
    if not cart:
        return [], 'empty cart rebuilt'
    keys, ep0 = E.keys_for(V['v12'], calls, k)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = []
    for l in cart:
        if secs[l] not in order: order.append(secs[l])
    owners = {l: order.index(secs[l]) + 1 for l in cart}
    T = NE[b['task_id']]
    out = []
    for rs in ('RS1', 'RS2'):
        items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(T[rs].get(s.lower(), []))) for s in order]
        for vn, ver in V.items():
            ep, _ = E.build(ver, calls, k, items, keys=keys)
            E.set_cart(ep, cart, calls[k]['step'] - 1)
            r = E.evaluate(ep, cart, owners)
            out.append({'race': 51, 'task': b['task_id'], 'agent': e['agent'], 'run': e['run'], 'eid': e['eid'], 'rs': rs, 'ver': vn,
                        'cart': cart, 'items': [(i[1], i[2], i[3]) for i in items], 'owners': owners, 'step': calls[k]['step'], 'res': r})
    return out, None

if __name__ == '__main__':
    eps = pickle.load(open('eps51.pkl', 'rb'))
    todo = [e for e in eps if e['body'] and e['body']['passed'] and e['body']['termination_code'] == 'placed_order']
    t0 = time.time(); n = 0; skipped = collections.Counter()
    with open('replay51.jsonl', 'w') as fo, Pool(12, initializer=init) as pool:
        for recs, why in pool.imap_unordered(work, todo, chunksize=4):
            if why: skipped[why] += 1
            for rec in recs:
                fo.write(json.dumps(rec, default=str) + '\n'); n += 1
    print('episodes', len(todo), 'records', n, 'skipped', dict(skipped), 'secs', round(time.time() - t0))
