"""Multi-line orders: lines sharing one listing category; lines whose category was never shown (my product map covers
category/area/kind/item_section in dict records and row strings with any id prefix)."""
import collections, pickle, sys
orders = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/orders.pkl', 'rb'))
out = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
for o in orders:
    if len(o['cart']) < 2: continue
    c = out[(o['race'], o['group'])]
    c['multi_line_orders'] += 1
    cats = [o['cats'].get(p) for p in o['cart']]
    if any(x is None for x in cats):
        c['line_with_no_category_seen'] += 1
    k = [x for x in cats if x]
    if len(k) != len(set(k)):
        c['TWO_LINES_ONE_CATEGORY'] += 1; c['TWO_LINES_ONE_CATEGORY_passed'] += o['passed']
        ex[o['group']].append((o['race'], o['task'], o['cat'], o['passed'], o['cart'], cats))
for k in sorted(out):
    print(k, dict(out[k]))
for g, v in ex.items():
    print(g, len(v))
    for x in v[:6]:
        print('   ', x)
