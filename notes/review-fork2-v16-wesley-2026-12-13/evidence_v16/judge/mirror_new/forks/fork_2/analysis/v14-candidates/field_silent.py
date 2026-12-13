"""v14 candidate 1, part D3: `silent_hold` on the field replay of races 49-51, with each run's own heard
requirements, as in e2-judge/replay/field_own.py.

For every placed order of every harvested agent, the final checkout state is built and v13's `silent_hold()` is
called. Each order is replayed twice: with the steps left that the run itself had, and with 20 steps left.

`pick_swap` is not replayed here. The race records do not carry the request text, so a task's cheapest-pick rule
(its precondition) is unknown. The request's own requirements are unknown too, and `pick_swap`'s proof needs them.

Limit: the replay store returns empty search pages, so `silent_hold`'s search finds nothing new. Its swaps go only
to listings the run had already read, which undercounts the moves.

Outcomes:
- moved, judged by the field's accepted set: a passed run moved to a listing not all accepted is a possible loss; a
  failed run moved to all accepted listings is a possible gain;
- hold, swap advised: the line could not be moved;
- hold, search shown: no read listing states the need. The model is told to check out as the cart stands if none fits.

Usage (in a replay work directory holding needs/parsed/eps pickles):
    python3 -I field_silent.py RACE [VERSION [NAME=PATH ...]]   (NAME=PATH adds a prototype under NAME)
"""
import sys
sys.dont_write_bytecode = True
import collections
import os
import pickle
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e2-judge', 'replay'))
import engine51 as E  # noqa: E402

RACE = int(sys.argv[1])
VER = sys.argv[2] if len(sys.argv) > 2 else 'v13'
for _spec in sys.argv[3:]:
    _n, _p = _spec.split('=', 1)
    E.PATHS[_n] = _p
NE = pickle.load(open(f'needs{RACE}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{RACE}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{RACE}.pkl', 'rb'))
ACC = collections.defaultdict(set)
FAILORD = collections.defaultdict(set)
MAXS = collections.defaultdict(int)
for e in EPS:
    b = e['body']
    if not b:
        continue
    MAXS[b['task_id']] = max(MAXS[b['task_id']], b['step_count'])
    if b['termination_code'] != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        continue
    (ACC if b['passed'] else FAILORD)[b['task_id']] |= set(E.cart_at(calls, k))
V = None


def init():
    global V
    V = E.Version(VER)


def home(task, item, secs_now):
    secs = NE[task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item:
        return next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
    if len(allsecs) == 1:
        return next(iter(allsecs))
    if len(secs) == 1:
        return secs[0]
    return None


def own(task, calls, upto, order):
    out = collections.defaultdict(list)
    for c in calls[:upto]:
        x = PARSED.get((task, c['reply'])) if c['reply'] else None
        if not x or x['ref']:
            continue
        h = home(task, x['item'], order)
        if h is None:
            continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[h]:
            out[h].append(need)
    return out


def build(calls, k, cart, task, left):
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = own(task, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + left
    return ep, store, items


def act(calls, k, cart, task, left):
    ep, store, items = build(calls, k, cart, task, left)
    if not any(m for _, _, _, m in items):
        return 'no heard requirement', None
    before = {i: q for i, q in store.cart.items() if q}
    txt = E.safe(ep.silent_hold)
    after = {i: q for i, q in store.cart.items() if q}
    if isinstance(txt, str) and txt.startswith('ERR'):
        return 'error: ' + txt[:60], None
    if not txt:
        return 'silent', None
    if before != after:
        allacc = all(i in ACC[task] for i in after)
        return f"moved -> {'all accepted' if allacc else 'not all accepted'}", (before, after)
    if 'swap the line for it' in txt:
        return 'hold, swap advised', (before, None)
    return 'hold, search shown', (before, None)


def work(e):
    b = e['body']
    t = b['task_id']
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        return None
    cart = E.cart_at(calls, k)
    if not cart:
        return None
    left = MAXS[t] - (calls[k]['step'] - 1)
    lab, info = act(calls, k, cart, t, left)
    lab20, info20 = act(calls, k, cart, t, 20)
    return b['passed'], lab, lab20, (t, e['agent'], e['run'], left, info20), e['agent']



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
    c = collections.Counter()
    c20 = collections.Counter()
    per_agent = collections.defaultdict(collections.Counter)
    ex = []
    placed = collections.Counter(e['body']['family'] for e in todo)
    read = collections.Counter()
    with Pool(14, initializer=init) as pool:
        for fam, r in pool.imap_unordered(work_family, todo, chunksize=4):
            if r is None:
                continue
            read[fam] += 1
            passed, lab, lab20, info, agent = r
            p = 'passed' if passed else 'failed'
            c[(p, lab)] += 1
            c20[(p, lab20)] += 1
            if lab20 not in ('silent', 'no heard requirement'):
                per_agent[agent][(p, lab20)] += 1
                ex.append((passed, lab20, info))
    print(f'race {RACE} version {VER}: placed orders {len(todo)}')
    report_read(placed, read)
    print('  at the steps left the run had:')
    for k2, v in sorted(c.items()):
        print('    ', k2, v)
    print('  with 20 steps left:')
    for k2, v in sorted(c20.items()):
        print('    ', k2, v)
    for a in ('sasu_v8', 'train'):
        print('  ', a, dict(per_agent[a]))
    pickle.dump(ex, open(f'field_silent{RACE}_{VER}.pkl', 'wb'))
    for x in sorted(ex, key=lambda z: (z[0], z[2][0]))[:60]:
        print('   ', 'PASS' if x[0] else 'FAIL', x[1], '|', x[2][:4], '|', x[2][4])
