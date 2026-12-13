"""Cart-write patterns per agent (race 52), to spot code-initiated writes (no model turn between):
 - swap: a cart write that changes the set of lines (a line replaced, added+removed)
 - shrink: the line count drops
 - pre-buy swap: a swap whose next call is a buy call (swap right before order)
 - post-refusal: a cart write right after a refused buy, with the next call a buy (rebuild_cart / late_swap shape)
 - back-to-back: two cart writes in consecutive steps
 - acc->non: a swap that removes an accepted listing of an item and puts a non-accepted line of the same item
 - non->acc: the reverse
By agent x world x shape; plus per-run lists of acc->non swaps for train and sasu_v8.
Usage: python3 -I -B cart_writes.py runs52.pkl"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
cat = D['cat']
AG = ('train', 'sasu_v8', 'Curlew2')


def refused(e):
    return isinstance(e[8], str) and '"refusal"' in e[8]


tab = collections.defaultdict(collections.Counter)
lists = []
for r in runs:
    if r['agent'] not in AG:
        continue
    T = tasks[r['task']]
    sh = 'several' if T['shape'] > 1 else 'one' if T['shape'] == 1 else 'none-passed'
    ev = r['events']
    key = (r['family'][:6], sh, r['agent'])
    k = tab[key]
    k['runs'] += 1
    cur = {}
    last_cart_step = None
    for i, e in enumerate(ev):
        if e[2] == 'view' and e[5] is not None:
            cur = dict(e[5])
            continue
        if e[2] != 'cart' or e[5] is None:
            continue
        new = e[5]
        k['writes'] += 1
        nxt = ev[i + 1] if i + 1 < len(ev) else None
        prv = ev[i - 1] if i > 0 else None
        changed = set(new) != set(cur)
        removed = set(cur) - set(new)
        added = set(new) - set(cur)
        if removed and added:
            k['swap'] += 1
        if len(new) < len(cur):
            k['shrink'] += 1
        if removed and nxt is not None and nxt[2] == 'end' and C.is_buy(nxt):
            k['pre-buy swap'] += 1
        if changed and nxt is not None and nxt[2] == 'end' and C.is_buy(nxt):
            k['pre-buy change'] += 1
        if prv is not None and prv[2] == 'end' and refused(prv) and nxt is not None and nxt[2] == 'end':
            k['post-refusal write then end'] += 1
        if prv is not None and prv[2] == 'end' and refused(prv):
            k['post-refusal write'] += 1
        if last_cart_step is not None and e[0] == last_cart_step + 1:
            k['back-to-back'] += 1
        for p in removed:
            c = cat.get(p)
            repl = [q for q in added if cat.get(q) == c]
            if p in T['accepted'] and repl and not any(q in T['accepted'] for q in repl):
                k['acc->non'] += 1
                lists.append((r['agent'], r['family'][:6], sh, r['task'], r['validator'][:6], 'PASS' if r['passed'] else 'fail', e[0], p, repl, 'next=' + (nxt[1] if nxt else '-')))
            if p not in T['accepted'] and any(q in T['accepted'] for q in repl):
                k['non->acc'] += 1
        last_cart_step = e[0]
        cur = dict(new)
    for e in ev:
        if e[2] == 'end' and refused(e):
            k['refused buys'] += 1
for key in sorted(tab):
    print(key, dict(tab[key]))
print()
for x in sorted(lists):
    if x[0] in ('train', 'sasu_v8'):
        print(*x)
