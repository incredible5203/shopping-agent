"""D4 shape-rule sensitivity: passing-order shape (fallback placed) vs frozen placed-order shape, per world; and
E3-4/E3-5-style paired differences under each rule with original (frozen) classes and with verifier classes."""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
from vcart import final_cart
import vcls
import field_divergence as FD
import race_process_probe as P
import shopper_replies as S
mine = [r for r in pickle.load(open('/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify/r52.pkl', 'rb')) if not r['missing']]
for r in mine: r['cart'] = final_cart(r)
by = collections.defaultdict(list)
for r in mine: by[r['task']].append(r)
def size_mode(g, pred):
    s = collections.Counter(len(r['cart']) for r in g if r['term'] == 'placed_order' and r['cart'] and pred(r))
    return s.most_common(1)[0][0] if s else None
shape_pass, shape_placed = {}, {}
for t, g in by.items():
    m = size_mode(g, lambda r: r['passed'])
    if m is None: m = size_mode(g, lambda r: True)
    shape_pass[t] = 'several' if m and m > 1 else 'one'
    m2 = size_mode(g, lambda r: True)
    shape_placed[t] = 'several' if m2 and m2 > 1 else 'one'
c = collections.Counter((by[t][0]['world'][:6], shape_pass[t], shape_placed[t]) for t in by)
print('world, passing-order shape (fallback placed), placed-order shape:', sorted(c.items()))
# original classes: heard via frozen reply_class on FD-style pairs
fd = FD.load('/work/_tensor/oro/harvest/race52-2026-12-13/raw2')
spread = S.reply_spread(fd)
fby = collections.defaultdict(list)
for r in fd: fby[r['task']].append(r)
vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in fby.items()}
for r in fd:
    r['heard'] = set()
    for _, reply in r['pairs']:
        kind, props = S.reply_class(reply, spread, vocab[r['task']])
        if kind == 'requirement': r['heard'] |= props
for t, g in fby.items():
    h = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
    for r in g: r['held'] = h
sp, byv, vv, cnt = vcls.annotate(mine)
def e34(runs, shape, name):
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        if r['held']:
            per[(r['agent'], shape[r['task']])][r['task']].append(len(r['heard'] & r['held']) / len(r['held']))
    out = []
    for sh in ('one', 'several'):
        a = per[(name, sh)]; b = per[('sasu_v8', sh)]
        diffs = [sum(a[t]) / len(a[t]) - sum(b[t]) / len(b[t]) for t in a if t in b]
        hi = sum(d > 0 for d in diffs); lo = sum(d < 0 for d in diffs)
        out.append(f'{sh}: {sum(diffs) / len(diffs) * 100:+.1f} pts over {len(diffs)} tasks ({hi}/{lo})')
    return '; '.join(out)
for name in ('train', 'Curlew2'):
    print(f'{name}: original classes, placed-order shape: {e34(fd, shape_placed, name)}')
    print(f'{name}: original classes, passing-order shape: {e34(fd, shape_pass, name)}')
    print(f'{name}: verifier classes, placed-order shape: {e34(mine, shape_placed, name)}')
    print(f'{name}: verifier classes, passing-order shape: {e34(mine, shape_pass, name)}')
print('--- shared validator 5FRa6j only (prereg pairing rule), placed-order shapes')
def e34v(runs, shape, name, vfield):
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        if r['held'] and r[vfield][:6] == '5FRa6j':
            per[(r['agent'], shape[r['task']])][r['task']].append(len(r['heard'] & r['held']) / len(r['held']))
    out = []
    for sh in ('one', 'several'):
        a = per[(name, sh)]; b = per[('sasu_v8', sh)]
        diffs = [sum(a[t]) / len(a[t]) - sum(b[t]) / len(b[t]) for t in a if t in b]
        out.append(f'{sh}: {sum(diffs) / len(diffs) * 100:+.1f} pts over {len(diffs)} tasks ({sum(d > 0 for d in diffs)}/{sum(d < 0 for d in diffs)})')
    return '; '.join(out)
print('train original classes:', e34v(fd, shape_placed, 'train', 'validator'))
print('train verifier classes:', e34v(mine, shape_placed, 'train', 'validator'))
