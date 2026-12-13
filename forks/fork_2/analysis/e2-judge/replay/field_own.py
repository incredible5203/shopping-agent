"""Net effect of v12's veto, field-wide, with each run's OWN heard requirements (its own shopper replies, parsed with the
race's templates; requirements from the request itself are unknown and not included). For every placed order of every
harvested agent (races 49-51): the final-checkout state, v12's ruled_lines(read=True); where it holds a line, what v12
does (ruled_hold with the inferred steps left if above tail+2, else late_ruled_decline; and ruled_hold with 20 left).
Passed runs: a hold ending in a decline or a swap to a non-accepted listing is a possible loss. Failed runs: a swap that
leaves only field-accepted listings is a possible gain (the run may have failed for another reason too)."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
RACE = int(sys.argv[1])
VER = sys.argv[2] if len(sys.argv) > 2 else 'v12'
for _spec in sys.argv[3:]:
    _n, _p = _spec.split('=', 1); E.PATHS[_n] = _p
NE = pickle.load(open(f'needs{RACE}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{RACE}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{RACE}.pkl', 'rb'))
ACC = collections.defaultdict(set); FAILORD = collections.defaultdict(set); MAXS = collections.defaultdict(int)
for e in EPS:
    b = e['body']
    if not b: continue
    MAXS[b['task_id']] = max(MAXS[b['task_id']], b['step_count'])
    if b['termination_code'] != 'placed_order': continue
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: continue
    (ACC if b['passed'] else FAILORD)[b['task_id']] |= set(E.cart_at(calls, k))
V = None
def init():
    global V
    V = E.Version(VER)
def klass(t, i): return 'accepted' if i in ACC[t] else 'failed-only' if i in FAILORD[t] else 'never ordered'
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
def build(calls, k, cart, task, left):
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = list(dict.fromkeys(secs.values()))
    src = own(task, calls, k, order)
    items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(src.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart); E.set_cart(ep, cart, 0); ep.max_steps = ep.step + left
    return ep, store, items
def act(calls, k, cart, task, left):
    ep, store, items = build(calls, k, cart, task, left)
    rl = E.safe(ep.ruled_lines, None, True)
    if not isinstance(rl, list) or not rl: return None, items
    if ep.left() > ep.tail() + 2:
        for attempt in range(3):
            before = {i: q for i, q in store.cart.items() if q}
            txt = E.safe(ep.ruled_hold)
            after = {i: q for i, q in store.cart.items() if q}
            if store.ended: return ('declined', [], rl), items
            if before != after:
                return ('swap', after, rl), items
            if not txt: return ('passes gate', before, rl), items
        return ('held twice, then declined', [], rl), items
    ok = E.safe(ep.order_proven, 'late ruled decline')
    if ok is not True: ep.decline_now(ep.roles.get('refuse'))
    end = store.ended
    if end and end[0] == 'bought': return ('late: proven basket bought', {i: q for i, q in end[1].items() if q}, rl), items
    return ('late: declined', [], rl), items
def label(task, passed, res):
    kind, basket, rl = res
    if kind in ('swap', 'late: proven basket bought', 'passes gate'):
        allacc = bool(basket) and all(i in ACC[task] for i in basket)
        return f"{kind} -> {'all accepted' if allacc else 'not all accepted'}"
    return kind
def work(e):
    b = e['body']; t = b['task_id']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return None
    cart = E.cart_at(calls, k)
    if not cart: return None
    left = MAXS[t] - (calls[k]['step'] - 1)
    res, items = act(calls, k, cart, t, left)
    if res is None: return (b['passed'], 'not held', None, None, e['agent'])
    res20, _ = act(calls, k, cart, t, 20)
    return (b['passed'], label(t, b['passed'], res), label(t, b['passed'], res20), (t, e['agent'], e['run'], left, [(x[0], x[2], klass(t, x[0])) for x in res[2]], items), e['agent'])

def work_family(e):
    return e['body']['family'], work(e)


def report_read(placed, read):
    """Orders read per world; a world whose placed orders yield none stops the script (exit 2)."""
    print('  placed orders read per world: ' + ', '.join(f"{w[:8]} {read[w]}/{n}" for w, n in sorted(placed.items())))
    empty = [w for w, n in placed.items() if n and not read[w]]
    if empty:
        print('ERROR: no placed order of these worlds was read (unknown tool roles or cart shapes): ' + ', '.join(empty))
        sys.exit(2)

if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    c = collections.Counter(); c20 = collections.Counter(); ex = []
    per_agent = collections.defaultdict(collections.Counter)
    placed = collections.Counter(e['body']['family'] for e in todo)
    read = collections.Counter()
    with Pool(14, initializer=init) as pool:
        for fam, r in pool.imap_unordered(work_family, todo, chunksize=4):
            if r is None: continue
            read[fam] += 1
            passed, lab, lab20, info, agent = r
            c[('passed' if passed else 'failed', lab)] += 1
            if lab20: c20[('passed' if passed else 'failed', lab20)] += 1
            if info: ex.append((passed, lab, lab20, info))
            if lab != 'not held': per_agent[agent][('passed' if passed else 'failed', lab)] += 1
    print(f'race {RACE} version {VER}: placed orders {len(todo)}')
    report_read(placed, read)
    print('  at the inferred steps left:')
    for k2, v in sorted(c.items()): print('    ', k2, v)
    print('  with 20 steps left (room):')
    for k2, v in sorted(c20.items()): print('    ', k2, v)
    for a in ('sasu_v8', 'train'):
        print('  ', a, dict(per_agent[a]))
    pickle.dump(ex, open(f'field_own{RACE}_{VER}.pkl', 'wb'))
    for x in sorted(ex, key=lambda z: (z[0], z[3][0])):
        print('   ', 'PASS' if x[0] else 'FAIL', x[1], '|', x[2], '|', x[3][:5])
