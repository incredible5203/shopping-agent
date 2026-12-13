"""Cart writes that replace a line by a cheaper line of the same item (category) - the shape of D1 pick_swap
(fork-only, agent_v13.py:12916) - by agent, with whether the write came right after another cart write (no
other call between) and whether the replaced line was accepted. Usage: python3 -I -B cheaper_swaps.py runs52.pkl"""
import sys, os, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
cat, price = D['cat'], D['price']


def pr(p):
    try:
        return float(re.sub(r'[^0-9.]', '', str(price.get(p))))
    except ValueError:
        return None


tab = collections.Counter(); rows = []
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'):
        continue
    T = tasks[r['task']]
    cur, prev_kind = {}, None
    ev = r['events']
    for i, e in enumerate(ev):
        if e[2] == 'view' and e[5] is not None:
            cur = dict(e[5]); prev_kind = 'view'; continue
        if e[2] == 'cart' and e[5] is not None:
            new = e[5]
            removed = set(cur) - set(new); added = set(new) - set(cur)
            for p in removed:
                for q in added:
                    if cat.get(p) == cat.get(q) and pr(p) is not None and pr(q) is not None and pr(q) < pr(p):
                        b2b = prev_kind == 'cart' and i > 0 and ev[i - 1][0] == e[0] - 1
                        k = (r['agent'], r['family'][:6], 'right after a cart write' if b2b else 'other')
                        tab[k] += 1
                        tab[(r['agent'], 'all', 'accepted replaced by non-accepted')] += (p in T['accepted'] and q not in T['accepted'])
                        tab[(r['agent'], 'all', 'non-accepted replaced by accepted')] += (p not in T['accepted'] and q in T['accepted'])
                        rows.append((r['agent'], r['family'][:6], r['task'], r['validator'][:6], 'PASS' if r['passed'] else 'fail', e[0], p, pr(p), q, pr(q), 'B2B' if b2b else '', 'ACC->non' if p in T['accepted'] and q not in T['accepted'] else '', [n[:60] for n in e[9]]))
            cur = dict(new)
        prev_kind = e[2]
for k in sorted(tab):
    print(k, tab[k])
for x in sorted(rows):
    if x[0] in ('train', 'sasu_v8') and (x[10] or x[11]):
        print(*x)
