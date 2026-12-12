"""What v12 does at each field-accepted final checkout where its gate flags an accepted line (race 51, RS1 and RS2):
runs the agent's own ruled_hold (room: 20 steps left) up to three checkout attempts with an unchanged cart, and its
late_ruled_decline branch (1 and 3 steps left), offline (Store stub, no model). A swap's or proven basket's listing is
classed against the field: accepted (in a passing order of the task), failed-only (only in failing orders), never ordered."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
R = [json.loads(l) for l in open('replay51.jsonl')]
eps = {e['eid']: e for e in pickle.load(open('eps51.pkl', 'rb'))}
V = E.Version('v12')
ACC = pickle.load(open('accepted51.pkl', 'rb'))
ORDERED_FAIL = collections.defaultdict(set)
for e in eps.values():
    b = e['body']
    if b['termination_code'] == 'placed_order' and not b['passed']:
        calls = E.calls_of(b); k = E.final_buy(calls)
        if k is not None:
            ORDERED_FAIL[b['task_id']] |= set(E.cart_at(calls, k))
def klass(task, i):
    return 'accepted' if i in ACC.get(task, ()) else 'failed-only' if i in ORDERED_FAIL[task] else 'never ordered'
def state(r, left):
    e = eps[r['eid']]; calls = E.calls_of(e['body']); k = E.final_buy(calls)
    items = [(s.lower(), s, q, mu) for s, q, mu in r['items']]
    ep, store = E.build(V, calls, k, items)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(r['cart'])
    E.set_cart(ep, r['cart'], 0)
    ep.max_steps = ep.step + left
    return ep, store
out = collections.Counter(); rows = []
for rs in ('RS1', 'RS2'):
    for r in R:
        if r['rs'] != rs or r['ver'] != 'v12': continue
        rl = r['res']['ruled_lines_read']
        if not isinstance(rl, list) or not rl: continue
        acc_flag = [x[0] for x in rl if x[0] in ACC[r['task']]]
        if not acc_flag: continue
        # room: ruled_hold, up to three checkout attempts with the cart unchanged
        ep, store = state(r, 20)
        seq = []
        for attempt in range(3):
            if ep.finished: break
            before = dict(store.cart)
            txt = E.safe(ep.ruled_hold)
            after = dict(store.cart)
            if store.ended:
                seq.append('DECLINED'); break
            if {i: q for i, q in before.items() if q} != {i: q for i, q in after.items() if q}:
                new = [i for i, q in after.items() if q and i not in before]
                seq.append('SWAP->' + ','.join(f'{i}({klass(r["task"], i)})' for i in new)); break
            seq.append('HOLD note' if txt else 'pass')
            if not txt: break
        room = ' / '.join(seq)
        late = {}
        for left in (3, 1):
            ep, store = state(r, left)
            stuck = ep.ruled_lines(read=True)
            if stuck and 1 <= ep.left() <= max(ep.limits.hold_steps, ep.tail() + 2):
                ok = E.safe(ep.order_proven, 'late ruled decline')
                if ok is not True:
                    ep.decline_now(ep.roles.get('refuse'))
                end = store.ended
                if end and end[0] == 'bought':
                    bought = [i for i, q in end[1].items() if q and q > 0]
                    newl = [i for i in bought if i not in r['cart']]
                    late[left] = 'BOUGHT ' + (','.join(f'{i}({klass(r["task"], i)})' for i in newl) if newl else 'same cart(accepted)')
                elif end:
                    late[left] = 'DECLINED'
                else:
                    late[left] = 'no end'
            else:
                late[left] = 'not in branch'
        out[(rs, 'room', room.split('->')[0] + ('->' + room.split('(')[1].split(')')[0] if 'SWAP' in room else ''))] += 1
        out[(rs, 'late3', late[3].split(' ')[0] + (' ' + late[3].split('(')[1].split(')')[0] if 'BOUGHT' in late[3] else ''))] += 1
        rows.append((rs, r['task'], r['agent'], r['run'], acc_flag, room, late))
for k, v in sorted(out.items()): print(k, v)
for x in rows: print(x)
