"""Task shapes and whether accepted listings of several-item tasks separate by category (one category per item)."""
import sys, collections
sys.path.insert(0, '.')
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
cat = D['cat']
cnt = collections.Counter()
for t, x in sorted(tasks.items()):
    cnt[(x['family'], 'several' if x['shape'] > 1 else 'one' if x['shape'] == 1 else 'none passed')] += 1
print(dict(cnt))
bad = 0
for t, x in sorted(tasks.items()):
    if x['shape'] < 2:
        continue
    cats_per_order = [collections.Counter(cat.get(p, '?') for p in o) for o in x['orders']]
    dup = [c for c in cats_per_order if any(v > 1 for v in c.values())]
    allcats = collections.Counter(cat.get(p, '?') for p in x['accepted'])
    print(t, x['family'][:6], 'shape', x['shape'], 'pass', x['npass'], '/', x['n'], 'orders', len(x['orders']), 'cats', dict(allcats), 'orders w/ dup cat', len(dup))
    bad += bool(dup)
print('tasks with a duplicate category inside a passing order:', bad)
