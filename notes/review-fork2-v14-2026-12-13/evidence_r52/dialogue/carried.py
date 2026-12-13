"""Held points by how widely the run's own pre-question key table carries them (share of read listings with the key)
and by spread (distinct/carried): where each agent first listed them in its item lane, and whether heard.
Usage: python3 -I -B carried.py PKL"""
import sys, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
from keytable import table, norm, cat_of
runs = pickle.load(open(sys.argv[1], 'rb'))
ctx = core.annotate(runs)
core.annotate_refined(runs, ctx)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
# item phrase of each held point: from field requirement replies (most common question item key naming it)
point_item = {}
for t, g in by.items():
    c = collections.defaultdict(collections.Counter)
    for r in g:
        for m in r['msgs']:
            if m['cls2'] == 'requirement':
                for p in m['named2']:
                    c[p][m['item']] += 1
    point_item[t] = {p: cc.most_common(1)[0][0] for p, cc in c.items()}
res = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8', 'Curlew2') or not r['msgs']:
        continue
    tab = table(r, r['msgs'][0]['step'])
    for p in r['held2']:
        phrase = point_item[r['task']].get(p)
        cat = cat_of(tab, phrase)
        k = tab[cat]['keys'].get(norm(p)) if cat else None
        if k is None:
            grp = 'not in table'
        else:
            share = k[0] / tab[cat]['read']
            grp = ('carried by most' if share > 0.5 else 'carried by half or fewer') + (', many-valued' if k[1] >= max(3, 0.6 * k[0]) else ', few-valued')
        # lane rank within the point's item
        ikey = None
        lane = []
        for m in r['msgs']:
            if m['props'] and m['item'] and cat and cat_of(tab, m['item']) == cat:
                lane += [x for x in m['props'] if x not in lane]
        pos = lane.index(p) if p in lane else None
        key = 'never' if pos is None else ('lane 0' if pos == 0 else 'lane 1-2' if pos <= 2 else 'lane 3+')
        for g2 in (grp, 'ALL'):
            res[r['agent']][g2][key] += 1
            res[r['agent']][g2]['heard'] += p in r['heard2']
            res[r['agent']][g2]['n'] += 1
for g2 in sorted({g for a in res for g in res[a]}):
    for a in ('train', 'sasu_v8', 'Curlew2'):
        c = res[a][g2]
        print(f"  {g2:42s} {a:8s} n={c['n']:3d} heard {c['heard']:3d} ({c['heard'] / max(c['n'], 1):4.0%})  " +
              ' '.join(f'{k}:{c[k]}' for k in ('lane 0', 'lane 1-2', 'lane 3+', 'never')))
