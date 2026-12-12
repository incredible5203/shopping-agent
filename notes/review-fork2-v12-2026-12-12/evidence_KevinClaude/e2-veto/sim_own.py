"""v12's gate actions at an agent's own executed checkouts whose cart holds a field-accepted line that v12 holds,
under the requirements that run itself had heard (OWN). Room branch: the agent's own ruled_hold, three attempts with
the cart unchanged, at the inferred steps left (if above tail+2) and at 20 left; late branch: late_ruled_decline at the
inferred steps left when it is 1..tail+2. Offline Store stub (per-line cart tool), no model."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
import importlib
RACE = int(sys.argv[1]); FILE = sys.argv[2]
os.environ['RACE'] = str(RACE)
S = importlib.import_module('stepsN')
S.init()
V = S.V
eps = {(e['agent'], e['task'], e['run']): e for e in S.eps}
ORDERED_FAIL = collections.defaultdict(set)
for e in S.eps:
    b = e['body']
    if b and b['termination_code'] == 'placed_order' and not b['passed']:
        calls = E.calls_of(b); k = E.final_buy(calls)
        if k is not None: ORDERED_FAIL[b['task_id']] |= set(E.cart_at(calls, k))
def klass(task, i):
    return 'accepted' if i in S.ACC.get(task, ()) else 'failed-only' if i in ORDERED_FAIL[task] else 'never ordered'
def build(r, left):
    e = eps[(r['agent'], r['task'], r['run'])]; calls = E.calls_of(e['body']); j = r['j']
    cart = r['cart']
    keys, ep0 = E.keys_for(V, calls, j)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = list(dict.fromkeys(secs.values()))
    src = S.own_needs(r['task'], calls, j, order)
    items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(src.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, j, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + left
    return ep, store
def room(r, left):
    ep, store = build(r, left); seq = []
    for attempt in range(3):
        before = {i: q for i, q in store.cart.items() if q}
        txt = E.safe(ep.ruled_hold)
        after = {i: q for i, q in store.cart.items() if q}
        if store.ended: seq.append('DECLINED'); break
        if before != after:
            seq.append('SWAP->' + ','.join(f'{i}({klass(r["task"], i)})' for i in after if i not in before)); break
        seq.append('HOLD' if txt else 'pass')
        if not txt: break
    return ' / '.join(seq)
def late(r, left):
    ep, store = build(r, left)
    stuck = ep.ruled_lines(read=True)
    if not (stuck and 1 <= ep.left() <= max(ep.limits.hold_steps, ep.tail() + 2)): return 'not in late branch'
    ok = E.safe(ep.order_proven, 'late ruled decline')
    if ok is not True: ep.decline_now(ep.roles.get('refuse'))
    end = store.ended
    if end and end[0] == 'bought':
        b = [i for i, q in end[1].items() if q]
        new = [i for i in b if i not in r['cart']]
        return 'BOUGHT ' + (','.join(f'{i}({klass(r["task"], i)})' for i in new) or 'same')
    return 'DECLINED' if end else 'no end'
R = [json.loads(l) for l in open(FILE)]
for r in R:
    if r['role'] != 'buy' or not r['ok'] or not r.get('gate'): continue
    g = r['gate']['OWN']
    rl = g['ruled_lines_read'] if isinstance(g['ruled_lines_read'], list) else []
    acc = [x[0] for x in rl if g['lines'][x[0]]['accepted']]
    if not acc: continue
    left = g['left']
    a = room(r, left) if left > 3 else '-'
    b = late(r, left) if left <= 4 else '-'
    print(f"race {RACE} {r['agent']} {r['task']} run{r['run']} {r['val']} {'PASS' if r['passed'] else 'FAIL'} checkout@{r['step']} inferred left={left} accepted held={acc} reasons={[x[2] for x in rl]} needs={g['needs']}")
    print(f"      at inferred left: room={a} late={b} | with 20 left: room={room(r, 20)}")
