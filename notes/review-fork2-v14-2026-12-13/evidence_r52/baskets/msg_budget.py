"""Message use per run (race 52): messages sent, item-property questions vs other messages (process / explanation /
confirmation), and whether a pacing reply was followed by a re-ask; by agent, world and shape. Lists every train /
sasu_v8 non-question message with its position. Usage: python3 -I -B msg_budget.py runs52.pkl"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heldpairs as HP
runs, by, tasks = HP.runs, HP.by, HP.tasks
AG = ('train', 'sasu_v8', 'Curlew2')
tab = collections.defaultdict(collections.Counter)
listing = []
for r in runs:
    if r['agent'] not in AG:
        continue
    sh = tasks[r['task']]['shape']
    shape = 'several' if sh > 1 else 'one' if sh == 1 else 'none-passed'
    q = [x for x in r['replies'] if HP.ordered_props(x[1])]
    o = [x for x in r['replies'] if not HP.ordered_props(x[1])]
    key = (r['family'][:6], shape, r['agent'])
    tab[key]['runs'] += 1
    tab[key]['msgs'] += len(r['replies'])
    tab[key]['questions'] += len(q)
    tab[key]['other'] += len(o)
    tab[key]['runs with other'] += bool(o)
    tab[key]['runs with other & pass'] += bool(o) and r['passed']
    tab[key]['runs without other & pass'] += (not o) and r['passed']
    for f in HP.pacing_followups(r):
        tab[key][f] += 1
    if r['agent'] in ('train', 'sasu_v8'):
        for i, x in enumerate(r['replies']):
            if not HP.ordered_props(x[1]):
                listing.append((r['family'][:6], shape, r['task'], r['agent'], r['validator'][:6], 'PASS' if r['passed'] else 'fail', f'{i + 1}/{len(r["replies"])}', x[1][:120], x[3]))
for k in sorted(tab):
    c = tab[k]
    print(k, dict(c))
print()
for x in sorted(listing):
    print(*x)
