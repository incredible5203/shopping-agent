"""v17's end-path replay for DF: `finish`'s fill, which the decline-path judge does not reach.

Added after the suite. It is not pre-registered: its counts are reported and each harm is traced, but it does not
pass or fail v17 by itself.

**Why.** DF returns `cart_holding` and `whole_cart` to the source's text, so `finish` (the end-of-run fallback,
`end_episode -> finish`) fills only stated fits. `decline_replay.py` replays the refusal call alone. `checks/finish.py`
shows the change on three cases (P-A's fills of listings that do not state the property).

**The state.** Every run of every harvested agent is rebuilt at its last decisive call: its final accepted checkout,
else its first refusal call, else its last call. The cart is the cart it held then; the heard requirements are its own
up to that call (as `decline_replay.py`). A run with an empty cart gets the task's sections as its items.

**The task-items mode** (`--task-items`). On a task with two or more sections, the items are the task's sections,
not the cart's, so a cart that lacks an item is replayed as short. This is the case `whole_cart`'s fill
(`fill_short_cart`) acts on; the default mode never builds it.

**The call.** `finish()` with no model (model calls return nothing), at two step counts: `finish_keep()` + the item
count + `fill_cart_keep` (the least that lets `cart_holding` fill an empty cart), and 20.

**The outcome and the accounting** are `decline_replay.py`'s: bought, filled, declined, held; harm, rescue, neutral.

Usage (in a replay work directory):  python3 -I -B finish_replay.py RACE VERSION [NAME=PATH ...] [--task-items]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'e2-judge', 'replay'))
import decline_replay as D  # noqa: E402
import engine51 as E  # noqa: E402

G = D.G


def _act(calls, k, cart, t, left):
    V = G['V']
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values())) or list(G['ne'][t]['sections'] or [])
    tsecs = list(G['ne'][t]['sections'] or [])
    if G.get('task_items') and len(tsecs) >= 2:
        names = {s.lower(): s for s in secs.values() if s}
        order = [names.get(s, s) for s in tsecs]
    src = D._own(t, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if (secs.get(line) or '').lower() == s.lower()) or 1, list(src.get(s.lower(), []))) for s in order]
    if not items:
        return 'no items'
    try:
        ep, store = E.build(V, calls, k, items, keys=keys)
    except Exception as ex:
        return f'build error {type(ex).__name__}'
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    if left is None:
        left = ep.finish_keep() + len(ep.items) + ep.limits.fill_cart_keep
    ep.max_steps = ep.step + left
    before = {i: q for i, q in store.cart.items() if q}
    try:
        ep.finish()
    except Exception as ex:
        return f'call error {type(ex).__name__}'
    after = {i: q for i, q in store.cart.items() if q}
    if store.ended and store.ended[0] == 'bought':
        return ('bought', sorted(i for i, q in store.ended[1].items() if q))
    if store.ended:
        return ('declined', [])
    if after != before and after:
        return ('filled', sorted(after))
    return ('held', [])


def _work(e):
    b = e['body']
    t = b['task_id']
    calls = E.calls_of(b)
    if not calls:
        return b['family'], None
    k = E.final_buy(calls)
    if k is None:
        ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        k = ks[0] if ks else len(calls) - 1
    cart = E.cart_at(calls, k)
    out = [_act(calls, k, cart, t, left) for left in (None, 20)]
    return b['family'], (b['passed'], b['termination_code'], out, (t, e['agent'], e['run']))


def main():
    from multiprocessing import Pool
    race, ver = int(sys.argv[1]), sys.argv[2]
    G['task_items'] = '--task-items' in sys.argv[3:]
    for spec in sys.argv[3:]:
        if spec == '--task-items':
            continue
        n, p = spec.split('=', 1)
        E.PATHS[n] = p
    G['ver'] = ver
    tag = '_task' if G['task_items'] else ''
    G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
    _, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
    eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    G['acc'] = collections.defaultdict(set)
    for e in eps:
        b = e['body']
        if b and b['termination_code'] == 'placed_order' and b['passed']:
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                G['acc'][b['task_id']] |= set(E.cart_at(calls, k))
    todo = [e for e in eps if e['body']]
    counts = [collections.Counter(), collections.Counter()]
    kinds = [collections.Counter(), collections.Counter()]
    per_run = {}
    with Pool(14, initializer=D._init) as pool:
        for fam, r in pool.imap_unordered(_work, todo, chunksize=4):
            if r is None:
                continue
            passed, term, out, info = r
            per_run[info] = (passed, term, out)
            for j, res in enumerate(out):
                lab = D._label(passed, term, res, info[0])
                counts[j][lab] += 1
                kinds[j][(('passed' if passed else 'failed'), res[0] if isinstance(res, tuple) else res)] += 1
    print(f'race {race} version {ver}{tag}: runs replayed {sum(counts[0].values())}')
    for j, name in enumerate(('at the least end steps', 'with 20 steps left')):
        net = counts[j]['rescue'] - counts[j]['harm']
        print(f'  {name}: harms {counts[j]["harm"]}, rescues {counts[j]["rescue"]}, net {net:+d}; outcomes {dict(sorted(kinds[j].items()))}')
    pickle.dump({'counts': counts, 'kinds': kinds, 'per_run': per_run, 'acc': dict(G['acc'])}, open(f'finish_replay{race}_{ver}{tag}.pkl', 'wb'))


if __name__ == '__main__':
    main()
