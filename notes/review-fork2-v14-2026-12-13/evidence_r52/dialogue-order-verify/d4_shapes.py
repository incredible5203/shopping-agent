"""D4: task shapes from a cart parser that reads race-52 carts; frozen heard_by_shape re-run with patched w-8e8a orders
(original classes) -> E3-4/E3-5; and with verifier classes."""
import sys, pickle, collections, io, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
from vcart import final_cart
import vcls
mine = [r for r in pickle.load(open('/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify/r52.pkl', 'rb')) if not r['missing']]
for r in mine: r['cart'] = final_cart(r)
key = {(r['agent'], r['task'], r['validator']): r for r in mine}
by = collections.defaultdict(list)
for r in mine: by[r['task']].append(r)
def shape_of(g, passing):
    sizes = collections.Counter(len(r['cart']) for r in g if r['term'] == 'placed_order' and r['cart'] and (r['passed'] or not passing))
    return 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
for passing in (True, False):
    c = collections.Counter((g[0]['world'][:6], shape_of(g, passing)) for g in by.values())
    print('shape by', 'passing orders' if passing else 'placed orders (frozen rule)', sorted(c.items()))
import field_divergence as FD
import heard_by_shape as H
orig = FD.load
def patched(raw):
    runs = orig(raw)
    for r in runs:
        m = key.get((r['agent'], r['task'], r['validator'][:6]))
        if m and m['world'].startswith('w-8e8a'):
            r['order'] = frozenset(m['cart'])
    return runs
FD.load = patched
sys.argv = ['heard_by_shape.py', '/work/_tensor/oro/harvest/race52-2026-12-13/raw2', '--agents', 'train', 'sasu_v8', 'Curlew2']
print('--- frozen heard_by_shape, original classes, w-8e8a orders patched')
H.main()
# verifier classes, same shape rule (placed orders), task-level mean of per-task differences
sp, byv, vocab, cnt = vcls.annotate(mine)
shape = {t: shape_of(g, False) for t, g in by.items()}
per = collections.defaultdict(lambda: collections.defaultdict(list))
for r in mine:
    if r['held']:
        per[(r['agent'], shape[r['task']])][r['task']].append(len(r['heard'] & r['held']) / len(r['held']))
print('--- verifier classes, placed-order shapes')
for name in ('train', 'Curlew2'):
    for sh in ('one item', 'several items'):
        a = per[(name, sh)]; b = per[('sasu_v8', sh)]
        diffs = [sum(a[t]) / len(a[t]) - sum(b[t]) / len(b[t]) for t in a if t in b]
        print(f'   {name:8s} {sh:13s} {sum(diffs) / len(diffs) * 100:+.1f} points over {len(diffs)} tasks')
