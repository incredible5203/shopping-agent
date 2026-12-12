"""Quantity > 1 incidence and quantity/line agreement with passing runs' orders on the same task."""
import collections, pickle, json, sys
orders = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/orders.pkl', 'rb'))
passing = collections.defaultdict(list)
allruns = collections.defaultdict(list)
for o in orders:
    allruns[(o['race'], o['task'])].append(o)
    if o['passed']:
        passing[(o['race'], o['task'])].append(o['cart'])
out = collections.defaultdict(collections.Counter)
ex = collections.defaultdict(list)
for o in orders:
    g = o['group']; key = (o['race'], g)
    c = out[key]
    c['placed'] += 1
    gt1 = any(q > 1 for q in o['cart'].values())
    c['qty_gt1'] += gt1
    c['qty_gt1_passed'] += gt1 and o['passed']
    c['multi_line'] += len(o['cart']) >= 2
    P = passing.get((o['race'], o['task'])) or []
    # exclude the order itself from its own references
    Pself = [p for p in P]
    if o['passed']:
        Pself = list(P); Pself.remove(o['cart'])
    if not Pself:
        c['no_ref'] += 1
        continue
    c['with_ref'] += 1
    same = [p for p in Pself if set(p) == set(o['cart'])]
    if same:
        c['same_skus'] += 1
        if all(p != o['cart'] for p in same):
            c['SAME_SKUS_DIFF_QTY'] += 1; ex[('sameskus', g)].append((o['race'], o['task'], o['cat'], o['cart'], same[0]))
    if len(o['cart']) > max(len(p) for p in Pself):
        c['MORE_LINES'] += 1; ex[('more', g)].append((o['race'], o['task'], o['cat'], o['cart'], Pself[0]))
    if len(o['cart']) < min(len(p) for p in Pself):
        c['FEWER_LINES'] += 1; ex[('fewer', g)].append((o['race'], o['task'], o['cat'], o['cart'], Pself[0]))
    qp = sorted(o['cart'].values())
    if not any(sorted(p.values()) == qp for p in Pself):
        c['QTY_PROFILE_UNLIKE_ANY_PASS'] += 1; c['QPROF_passed'] += o['passed']
        ex[('qprof', g)].append((o['race'], o['task'], o['cat'], o['passed'], sorted(o['cart'].values()), [sorted(p.values()) for p in Pself][:3]))
    # total units differ from every pass
    if not any(sum(p.values()) == sum(o['cart'].values()) for p in Pself):
        c['TOTAL_UNITS_UNLIKE_ANY_PASS'] += 1
for r in ['49', '50', '51']:
    for g in ['train_v1', 'train_v2', 'sasu_v8', 'field']:
        if out[(r, g)]:
            print(r, g, dict(out[(r, g)]))
for k, v in ex.items():
    if k[1] != 'field':
        for x in v[:8]:
            print(k, x)
print('field examples:')
for k, v in ex.items():
    if k[1] == 'field':
        print(k, len(v), v[:2])
