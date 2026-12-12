"""Placed orders: the tracked final cart (lines, quantities) against the task's passing runs.
- quantity mismatch: same SKU set as some passing cart, different quantities;
- missing line / extra line: fewer / more lines than every passing cart of the task;
- shared category among lines; lines with no category seen.
Per group and race. Read-only over the compact pickle."""
import collections, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from situations import track  # noqa
eps = load()
passing = collections.defaultdict(list)
rows = []
for e in eps:
    if e['term'] != 'placed_order':
        continue
    notes, limits, final, blind = track(e)
    if not final or not final['cart']:
        continue
    cart = {i: int(round(q)) for i, q in final['cart'].items()}
    rows.append((e, cart))
    if e['passed']:
        passing[(e['race'], e['task'])].append(cart)
out = collections.defaultdict(collections.Counter)
ex = collections.defaultdict(list)
for e, cart in rows:
    g = who(e)
    o = out[(e['race'], g)]
    o['placed_tracked'] += 1
    P = passing.get((e['race'], e['task'])) or []
    if any(q > 1 for q in cart.values()):
        o['has_qty_gt1'] += 1
    if not P:
        o['no_passing_reference'] += 1
        continue
    o['with_reference'] += 1
    nl = len(cart)
    pl = [len(p) for p in P]
    if nl > max(pl):
        o['more_lines_than_any_pass'] += 1
        o['more_lines_than_any_pass_passed'] += e['passed']
        if len(ex[('extra', g)]) < 5:
            ex[('extra', g)].append((e['race'], e['task'], e['cat'], cart, P[0]))
    if nl < min(pl):
        o['fewer_lines_than_any_pass'] += 1
        o['fewer_lines_than_any_pass_passed'] += e['passed']
        if len(ex[('fewer', g)]) < 5:
            ex[('fewer', g)].append((e['race'], e['task'], e['cat'], cart, P[0]))
    same_sku = [p for p in P if set(p) == set(cart)]
    if same_sku:
        o['same_skus_as_a_pass'] += 1
        if all(p != cart for p in same_sku):
            o['same_skus_diff_qty'] += 1
            o['same_skus_diff_qty_passed'] += e['passed']
            if len(ex[('qty', g)]) < 5:
                ex[('qty', g)].append((e['race'], e['task'], e['cat'], cart, same_sku[0]))
    # quantity profile vs passes (multiset of quantities)
    qp = sorted(cart.values())
    if not any(sorted(p.values()) == qp for p in P):
        o['qty_profile_unlike_any_pass'] += 1
        o['qty_profile_unlike_any_pass_passed'] += e['passed']
        o['qty_profile_unlike_any_pass_' + str(e['cat'])] += 1
        if len(ex[('qprof', g)]) < 6:
            ex[('qprof', g)].append((e['race'], e['task'], e['cat'], sorted(cart.values()), sorted(P[0].values())))
for r in '49 50 51'.split():
    print('== race', r)
    for g in ['train_v1', 'train_v2', 'sasu_v8', 'field']:
        o = out[(r, g)]
        if o:
            print(f'  {g:9s}', ', '.join(f'{k} {v}' for k, v in sorted(o.items())))
print()
for k, v in ex.items():
    if k[1] != 'field' or k[0] in ('qty',):
        for x in v:
            print(k, x)
