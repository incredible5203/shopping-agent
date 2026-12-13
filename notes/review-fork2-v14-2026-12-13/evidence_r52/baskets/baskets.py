"""Per-run several-item basket audit (race 52, all worlds) for train, sasu_v8, Curlew2.

For every several-item task (shape = most common line count of the field's passing orders > 1) and every run:
items = categories of the task's accepted listings (lines of the field's passing orders); per item, the final-cart
line, whether it is accepted, how far the run got with an accepted listing of that item (carted / opened / shown /
never shown), whether the item's held-back (category, property) pairs were heard, and whether an accepted listing of
that item was in the cart earlier and left it (swap away).
Writes rows to baskets_rows.jsonl and prints a per-task table.
Usage: python3 -I -B baskets.py runs52.pkl [AGENTS...]
"""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import hear as H

D, runs, by, tasks = C.load(sys.argv[1])
AG = sys.argv[2:] or ['train', 'sasu_v8', 'Curlew2']
cat = D['cat']
held, _ = H.attach(runs, by, tasks, cat)


def audit(r):
    t = tasks[r['task']]
    items = sorted({cat.get(p) for p in t['accepted']} - {None})
    acc_by = {c: {p for p in t['accepted'] if cat.get(p) == c} for c in items}
    final = r['final']
    seq = C.carts(r)
    out = {'agent': r['agent'], 'task': r['task'], 'family': r['family'][:6], 'validator': r['validator'][:6],
           'passed': r['passed'], 'category': r['category'], 'placed': r['placed'], 'steps': r['steps'],
           'n_items': len(items), 'n_lines': len(final), 'items': {}, 'off_lines': [p for p in final if cat.get(p) not in items],
           'cart_writes': sum(1 for e in r['events'] if e[2] == 'cart'), 'msgs': len(r['pairs'])}
    for c in items:
        lines = [p for p in final if cat.get(p) == c]
        acc = acc_by[c]
        status = 'accepted' if set(lines) & acc else 'missing' if not lines else 'wrong'
        reach = ('carted' if r['carted'] & acc else 'opened' if r['opened'] & acc else 'shown' if r['seen'] & acc else 'never shown')
        hp = {x for x in held[r['task']] if x[0] == c}
        heard = hp & r['heard_pairs']
        # swap away: an accepted line of this item in some cart state, absent in the final cart
        left = []
        prev = {}
        for step, cart, kind in seq:
            for p in prev:
                if p in acc and p not in cart:
                    left.append((step, p, sorted(q for q in cart if cat.get(q) == c), kind))
            prev = cart
        out['items'][c] = {'status': status, 'lines': lines, 'reach': reach, 'held': sorted(p for _, p in hp),
                           'heard': sorted(p for _, p in heard), 'acc_left': left, 'n_acc': len(acc)}
    out['n_ok'] = sum(v['status'] == 'accepted' for v in out['items'].values())
    return out


rows = [audit(r) for r in runs if r['agent'] in AG and tasks[r['task']]['shape'] > 1]
with open('baskets_rows.jsonl', 'w') as fh:
    for x in rows:
        fh.write(json.dumps(x) + '\n')
for t in sorted({x['task'] for x in rows}):
    T = tasks[t]
    print(f"== {t} {T['family'][:6]} shape {T['shape']} field {T['npass']}/{T['n']}")
    for x in sorted((x for x in rows if x['task'] == t), key=lambda x: (AG.index(x['agent']), x['validator'])):
        its = '; '.join(f"{c[:14]}:{v['status'][:3]}/{v['reach'][:5]}/h{len(v['heard'])}of{len(v['held'])}{'/LEFT' if v['acc_left'] else ''}" for c, v in x['items'].items())
        print(f"   {x['agent'][:8]:8s} {x['validator']} {'PASS' if x['passed'] else 'fail'} {str(x['category'])[:22]:22s} lines {x['n_lines']} ok {x['n_ok']}/{x['n_items']} off {len(x['off_lines'])} cw {x['cart_writes']} m {x['msgs']} st {x['steps']} | {its}")
