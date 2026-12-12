"""My driver: for every case field_own flagged (passed or failed placed orders where v12's ruled_lines(read=True) holds a
line), rebuild the state with the engine's primitives and v12's own code, then record exactly what v12 does: the path
(hold/late), each swap (old -> new) and the class of each new listing (accepted / failed-only / never ordered), the
decline, and whether the swapped basket keeps one line per original item. Read-only on the harvest and the repo."""
import sys; sys.dont_write_bytecode = True
import os, pickle, collections, json
from multiprocessing import Pool
EV = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/'
SRC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/'
sys.path.insert(0, EV); sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-3-adv')
import engine51 as E
import ld
R = int(sys.argv[1])
NE = pickle.load(open(EV + 'needs51.pkl' if R == 51 else SRC + f'r2-replay/needs{R}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(EV + 'parsed51.pkl' if R == 51 else SRC + f'r2-replay/parsed{R}.pkl', 'rb'))
EX = pickle.load(open(EV + f'field_own{R}.pkl', 'rb'))
IX = {(e['task'], e['agent'], e['run']): e for e in ld.index(R)}
V = None
def init():
    global V
    V = E.Version('v12')
def home(task, item, secs_now):
    secs = NE[task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item: return next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
    if len(allsecs) == 1: return next(iter(allsecs))
    if len(secs) == 1: return secs[0]
    return None
def own(task, calls, upto, order):
    out = collections.defaultdict(list)
    for c in calls[:upto]:
        x = PARSED.get((task, c['reply'])) if c['reply'] else None
        if not x or x['ref']: continue
        h = home(task, x['item'], order)
        if h is None: continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[h]: out[h].append(need)
    return out
def run_case(calls, k, cart, task, left):
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = list(dict.fromkeys(secs.values()))
    src = own(task, calls, k, order)
    items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(src.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart); E.set_cart(ep, cart, 0); ep.max_steps = ep.step + left
    rl = E.safe(ep.ruled_lines, None, True)
    rec = {'left': left, 'tail': ep.tail(), 'ruled': rl if isinstance(rl, list) else str(rl), 'items': items}
    if not isinstance(rl, list) or not rl:
        rec['path'] = 'not held'; return rec
    if ep.left() > ep.tail() + 2:
        rec['path'] = 'hold'
        notes = []
        for attempt in range(3):
            before = {i: q for i, q in store.cart.items() if q}
            txt = E.safe(ep.ruled_hold)
            after = {i: q for i, q in store.cart.items() if q}
            notes.append(str(txt)[:300])
            if store.ended:
                rec['end'] = 'declined'; rec['notes'] = notes; return rec
            if before != after:
                rec['end'] = 'swap'; rec['before'] = before; rec['after'] = after; rec['notes'] = notes
                rec['swaps'] = [(t.get('out'), t.get('in')) for t in ep.trace if t.get('kind') == 'ruled_swap']
                return rec
            if not txt:
                rec['end'] = 'passes'; return rec
        rec['end'] = 'held, then declined'; rec['notes'] = notes; return rec
    rec['path'] = 'late'
    ok = E.safe(ep.order_proven, 'late ruled decline')
    if ok is not True: ep.decline_now(ep.roles.get('refuse'))
    end = store.ended
    if end and end[0] == 'bought':
        rec['end'] = 'proven bought'; rec['before'] = dict(cart); rec['after'] = {i: q for i, q in end[1].items() if q}
    else:
        rec['end'] = 'declined'
    return rec
def work(x):
    passed, lab, lab20, info = x
    t, agent, run, left = info[:4]
    e = IX[(t, agent, run)]
    b = ld.body(R, e['eid'])
    calls = E.calls_of(b); k = E.final_buy(calls); cart = E.cart_at(calls, k)
    return (passed, lab, lab20, info[:4], run_case(calls, k, cart, t, left), run_case(calls, k, cart, t, 20))
if __name__ == '__main__':
    with Pool(12, initializer=init) as pool:
        res = pool.map(work, EX, chunksize=1)
    pickle.dump(res, open(f'swaps{R}.pkl', 'wb'))
    print('race', R, 'cases', len(res))
