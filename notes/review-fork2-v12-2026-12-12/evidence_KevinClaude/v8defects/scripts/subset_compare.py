"""train v2 vs sasu_v8 (race 51) and train v1 vs sasu_v8 (race 50), task-level, on subsets that carry the A3 triggers:
qty>1 in the passing carts, several lines, a checkout note (situation), an approval-like message in the field, a late requirement.
Shared-validator comparison where both ran (race 51: Crucible 5CAQAgXx); all runs otherwise."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from situations import track  # noqa
from exposure import ASK, text_args  # noqa
eps = load()
feat = collections.defaultdict(set)
runs = collections.defaultdict(list)
for e in eps:
    r = e['race']
    notes, limits, final, blind = track(e)
    if notes:
        feat[(r, e['task'])].add('note')
        for _, c, _ in notes:
            feat[(r, e['task'])].add('note_' + c)
    if e['passed'] and e['term'] == 'placed_order' and final and final['cart']:
        if any(q > 1.5 for q in final['cart'].values()):
            feat[(r, e['task'])].add('pass_qty_gt1')
        if len(final['cart']) >= 2:
            feat[(r, e['task'])].add('pass_multi_line')
    if any(ROLE.get(s['tool']) == 'message' and ASK.search(text_args(s) or str(s['msg'] or '')) for s in e['steps']):
        feat[(r, e['task'])].add('approval_msg_in_field')
    runs[(r, e['task'])].append(e)

def compare(r, a, b, val=None):
    res = collections.defaultdict(lambda: [0, 0, 0, 0, 0])  # tasks, a passes, b passes, a-only, b-only
    for (rr, t), rs in runs.items():
        if rr != r:
            continue
        A = [e for e in rs if who(e) == a and (val is None or e['validator'].startswith(val))]
        B = [e for e in rs if who(e) == b and (val is None or e['validator'].startswith(val))]
        if not A or not B:
            continue
        pa = sum(e['passed'] for e in A) / len(A)
        pb = sum(e['passed'] for e in B) / len(B)
        for f in ['all'] + sorted(feat[(r, t)]):
            x = res[f]
            x[0] += 1; x[1] += pa; x[2] += pb
            x[3] += max(0, pa - pb); x[4] += max(0, pb - pa)
    return res

for r, a, b, val in [('51', 'train_v2', 'sasu_v8', '5CAQAgXx'), ('51', 'train_v2', 'sasu_v8', None), ('50', 'train_v1', 'sasu_v8', None)]:
    print(f'== race {r}: {a} vs {b}' + (f' on validator {val}' if val else ' (all runs, per-task mean)'))
    res = compare(r, a, b, val)
    for f, x in sorted(res.items(), key=lambda kv: -kv[1][0]):
        print(f'   {f:22s} tasks {x[0]:3d}  {a} {x[1]:5.1f}  {b} {x[2]:5.1f}  {a}-only {x[3]:4.1f}  {b}-only {x[4]:4.1f}')
