"""Count runs whose last cart change before the first finishing call replaced one listing with another
(same number of listings, one out and one in), and whose first finishing call came within 3 steps of that change.
This is the shape pick_swap (D1) leaves when it executes a swap at checkout; the model can make it too, so sasu_v8
(no D1) is the baseline. Uses the builder's frozen loader read-only.
Run: python3 -I -B swap_before_finish.py <tools dir> <raw dir> [<raw dir> ...]"""
import sys, collections
sys.path.insert(0, sys.argv[1])
import g1_race_measures as g
for raw in sys.argv[2:]:
    runs = g.load(raw)
    c = collections.defaultdict(collections.Counter)
    for r in runs:
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        first = r['ends'][0] if r['ends'] else None
        c[r['agent']]['runs'] += 1
        if not first:
            continue
        states = [(si, s) for si, ci, s in r['carts'] if (si, ci) < first[:2]]
        if len(states) < 2:
            continue
        # last change
        k = len(states) - 1
        while k > 0 and states[k][1] == states[k - 1][1]:
            k -= 1
        if k == 0:
            continue
        a, b = set(dict(states[k - 1][1]) if not isinstance(states[k - 1][1], (set, frozenset)) else states[k - 1][1]), set(dict(states[k][1]) if not isinstance(states[k][1], (set, frozenset)) else states[k][1])
        if len(a) == len(b) and len(a - b) == 1 and len(b - a) == 1 and first[0] - states[k][0] <= 3:
            c[r['agent']]['swap_then_finish'] += 1
            c[r['agent']]['swap_then_finish_passed'] += bool(r['passed'])
            c[r['agent']]['swap_then_finish_no_order'] += r['term'] == 'no_final_order'
    print(raw.split('/')[-3] if raw.endswith('/') else raw, {k: dict(v) for k, v in c.items()})
