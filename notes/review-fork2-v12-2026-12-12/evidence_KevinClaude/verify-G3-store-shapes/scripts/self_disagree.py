"""An agent's two runs of one task that both placed orders with the same number of lines but different quantity
profiles: at least one of the two orders has wrong counts (the request's counts are fixed per task)."""
import collections, pickle
orders = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/orders.pkl', 'rb'))
by = collections.defaultdict(list)
for o in orders:
    by[(o['race'], o['agent'], o['task'])].append(o)
out = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
for (r, a, t), os_ in by.items():
    g = os_[0]['group']
    if len(os_) != 2: continue
    x, y = os_
    out[(r, g)]['tasks_with_two_orders'] += 1
    if len(x['cart']) == len(y['cart']):
        out[(r, g)]['same_line_count'] += 1
        if sorted(x['cart'].values()) != sorted(y['cart'].values()):
            out[(r, g)]['QTY_PROFILES_DIFFER'] += 1
            ex[g].append((r, a, t, sorted(x['cart'].values()), x['cat'], sorted(y['cart'].values()), y['cat']))
for k in sorted(out):
    if k[1] != 'field': print(k, dict(out[k]))
print('field:', {k[0]: dict(v) for k, v in out.items() if k[1] == 'field'})
for g in ['sasu_v8', 'train_v1', 'train_v2']:
    for x in ex[g]:
        print(g, x)
