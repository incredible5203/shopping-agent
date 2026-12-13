"""Variant of forks/fork_2/analysis/v14-candidates/field_silent.py (copied logic, read-only on the repo) that removes
its empty-search undercount: ep.value_search is replaced by a stub that returns a non-empty page text, as a real
search would. A silent line with no proven alternative then gives silent_hold's 'search shown' hold instead of ''.
Counts per version, by passed/failed and by whether the held line is in a passing order of the task (accepted).
Usage (in a replay work dir): python3 -I field_silent_holds.py RACE VERSION [NAME=PATH ...]"""
import sys
sys.dont_write_bytecode = True
import collections, os, pickle
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
RACE = int(sys.argv[1])
VER = sys.argv[2]
for _spec in sys.argv[3:]:
    _n, _p = _spec.split('=', 1)
    E.PATHS[_n] = _p
NE = pickle.load(open(f'needs{RACE}.pkl', 'rb'))
_, PARSED, _ = pickle.load(open(f'parsed{RACE}.pkl', 'rb'))
EPS = pickle.load(open(f'eps{RACE}.pkl', 'rb'))
ACC = collections.defaultdict(set)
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
    if b['passed']:
        ACC[b['task_id']] |= set(E.cart_at(calls, k))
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


def act(calls, k, cart, task, left):
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values()))
    src = own(task, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
    if not any(m for _, _, _, m in items):
        return 'no heard requirement', None
    ep, store = E.build(V, calls, k, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + left
    ep.value_search = lambda numbers, swap=None: '[stub search page: listings shown, none read states the value]'
    before = {i: q for i, q in store.cart.items() if q}
    txt = E.safe(ep.silent_hold)
    after = {i: q for i, q in store.cart.items() if q}
    held = [t for t in ep.trace if isinstance(t, dict) and t.get('kind') == 'silent_search']
    line = held[-1]['line'] if held else None
    need = held[-1]['need'] if held else None
    if isinstance(txt, str) and txt.startswith('ERR'):
        return 'error: ' + txt[:60], None
    if not txt:
        return 'silent', None
    acc = 'line accepted' if line in ACC[task] else 'line not accepted'
    if before != after:
        allacc = all(i in ACC[task] for i in after)
        return f"moved -> {'all accepted' if allacc else 'not all accepted'} ({acc})", (line, need)
    if 'swap the line for it' in txt:
        return f'hold, swap advised ({acc})', (line, need)
    return f'hold, search shown ({acc})', (line, need)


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
    return b['passed'], lab, lab20, (t, e['agent'], e['run'], left), info, info20, b['family']


if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    c = collections.Counter()
    c20 = collections.Counter()
    ex = []
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            if r is None:
                continue
            passed, lab, lab20, who, info, info20, fam = r
            p = 'passed' if passed else 'failed'
            c[(p, lab)] += 1
            c20[(p, lab20)] += 1
            if lab not in ('silent', 'no heard requirement') or lab20 not in ('silent', 'no heard requirement'):
                ex.append((p, lab, lab20, who, info, info20, fam))
    print(f'race {RACE} version {VER} (search stubbed non-empty): placed orders {len(todo)}')
    print('  at the steps left the run had:')
    for k2, v in sorted(c.items()):
        if k2[1] not in ('no heard requirement',):
            print('    ', k2, v)
    print('  with 20 steps left:')
    for k2, v in sorted(c20.items()):
        if k2[1] not in ('no heard requirement',):
            print('    ', k2, v)
    pickle.dump(ex, open(f'holds{RACE}_{VER}.pkl', 'wb'))
    agg = collections.Counter((x[0], x[1], x[2], x[3][0], (x[5] or x[4] or (None, None))[0], (x[5] or x[4] or (None, None))[1], x[6]) for x in ex)
    for kk, v in sorted(agg.items(), key=lambda z: (z[0][3], z[0][0])):
        print('   ', v, kk)
