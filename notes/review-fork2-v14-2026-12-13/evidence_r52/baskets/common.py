"""Shared helpers over runs52.pkl: final cart, task shape, accepted listings grouped by item (category)."""
import collections, pickle

BUY = {'order_item': None, 'TaskWrapUp': 'commit', 'order_end': 'checkout'}


def is_buy(e):
    tool, args = e[1], e[7] or {}
    if tool == 'order_item':
        return True
    if tool == 'TaskWrapUp':
        return args.get('LookupUsing') == 'commit'
    if tool == 'order_end':
        return args.get('lookup_using') == 'checkout'
    return False


def carts(r):
    """List of (step, cart) after each cart write or view (the cart sequence)."""
    out, cur = [], {}
    for e in r['events']:
        if e[2] in ('cart', 'view') and e[5] is not None:
            if e[5] != cur or e[2] == 'cart':
                out.append((e[0], dict(e[5]), e[2]))
            cur = e[5]
    return out


def final_cart(r):
    """Cart at the last buy call (or at the end if no buy)."""
    cur, at_buy = {}, None
    for e in r['events']:
        if e[2] in ('cart', 'view') and e[5] is not None:
            cur = dict(e[5])
        if e[2] == 'end' and is_buy(e):
            at_buy = dict(cur)
    return at_buy if at_buy is not None else cur


def load(path):
    D = pickle.load(open(path, 'rb'))
    runs = D['runs']
    for r in runs:
        r['final'] = final_cart(r)
        r['placed'] = r['term'] == 'placed_order'
        r['seen'], r['opened'], r['carted'] = set(), set(), set()
        for e in r['events']:
            if e[2] == 'search':
                r['seen'] |= set(e[4])
            elif e[2] == 'open' and not e[6]:
                r['opened'] |= set(e[3])
                r['seen'] |= set(e[3])
            elif e[2] == 'cart' and e[5] is not None:
                r['carted'] |= set(e[5])
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    tasks = {}
    for t, g in by.items():
        orders = [r['final'] for r in g if r['passed'] and r['placed'] and r['final']]
        sizes = collections.Counter(len(o) for o in orders)
        shape = sizes.most_common(1)[0][0] if sizes else 0
        accepted = set().union(set(), *[set(o) for o in orders])
        tasks[t] = {'family': g[0]['family'], 'shape': shape, 'accepted': accepted, 'orders': orders, 'n': len(g),
                    'npass': sum(r['passed'] for r in g)}
    return D, runs, by, tasks
