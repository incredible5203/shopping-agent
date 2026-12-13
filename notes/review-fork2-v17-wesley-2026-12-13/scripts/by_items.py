"""Passes by the number of items in a task (races 50-52), train against sasu_v8 and the consistent leaders, with each
task's step limit: where the fork's several-item deficit sits, and whether it sits where the plan would run on the
light model (cost + plan guess + steps-left room over the ceiling: long limits and large prompts).

usage: python3 -I -B by_items.py CACHE_DIR
"""
import collections
import pickle
import statistics
import sys

D = sys.argv[1]
LEADERS = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}
mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
tab = collections.defaultdict(lambda: collections.Counter())
lim = collections.defaultdict(list)
pair = collections.defaultdict(lambda: [0, 0])
for race in (50, 51, 52):
    runs = pickle.load(open(f'{D}/runs{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    for t, g in by.items():
        items = min(g[0]['items'], 5)
        band = 'limit<=60' if g[0]['limit'] <= 60 else 'limit 61-90' if g[0]['limit'] <= 90 else 'limit>90'
        key = (items, band)
        lim[items].append(g[0]['limit'])
        tab[key]['tasks'] += 1
        tab[key]['passable'] += any(r['passed'] for r in g)
        tr = sum(r['passed'] for r in g if r['agent'] == 'train')
        sa = sum(r['passed'] for r in g if r['agent'] == 'sasu_v8')
        le = [r['passed'] for r in g if r['agent'] in LEADERS]
        tab[key]['train'] += tr
        tab[key]['sasu'] += sa
        tab[key]['leaders'] += 2 * mean(le) if le else 0
        tab[key]['runs'] += 2
        if tr > sa:
            pair[key][0] += 1
        elif tr < sa:
            pair[key][1] += 1
print('items  step-limit band  tasks  passable  runs/agent   train  sasu_v8  leaders   train-sasu   tasks train better/worse')
for key in sorted(tab):
    c = tab[key]
    print(f"{key[0] if key[0] < 5 else '5+':>5}  {key[1]:14s}  {c['tasks']:5d}  {c['passable']:8d}  {c['runs']:8d}    {c['train']:5d}  {c['sasu']:7d}  {c['leaders']:7.1f}   {c['train'] - c['sasu']:+6d}        {pair[key][0]}/{pair[key][1]}")
print()
for items in sorted(lim):
    c = collections.Counter()
    for (i, b), v in tab.items():
        if i == items:
            c.update(v)
    p = [0, 0]
    for (i, b), v in pair.items():
        if i == items:
            p[0] += v[0]; p[1] += v[1]
    print(f"items {items if items < 5 else '5+'}: tasks {c['tasks']}, passable {c['passable']}, step limit median {statistics.median(lim[items]):.0f}; train {c['train']} sasu_v8 {c['sasu']} leaders {c['leaders']:.1f}; train-sasu {c['train'] - c['sasu']:+d}; tasks better/worse {p[0]}/{p[1]}")
