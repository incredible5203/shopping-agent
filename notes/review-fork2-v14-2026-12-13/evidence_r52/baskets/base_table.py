"""Pass counts by agent x world x shape (shape from the field's passing orders), failure categories,
and final-cart line counts for train / sasu_v8 / Curlew2."""
import sys, collections
sys.path.insert(0, '.')
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
AG = ['train', 'sasu_v8', 'Curlew2']
tab = collections.defaultdict(lambda: [0, 0])
for r in runs:
    if r['agent'] not in AG:
        continue
    t = tasks[r['task']]
    sh = 'several' if t['shape'] > 1 else 'one' if t['shape'] == 1 else 'none-passed'
    for key in ((r['agent'], r['family'][:6], sh), (r['agent'], 'all', sh)):
        tab[key][0] += r['passed']
        tab[key][1] += 1
for k in sorted(tab):
    print(k, '%d/%d' % tuple(tab[k]))
print()
print('failure category on several-item tasks (all worlds), by agent and world')
fc = collections.defaultdict(collections.Counter)
for r in runs:
    if r['agent'] in AG and tasks[r['task']]['shape'] > 1:
        fc[(r['agent'], r['family'][:6])][r['category']] += 1
for k in sorted(fc):
    print(k, dict(fc[k]))
print()
print('final-cart line count (placed runs) x pass, several-item tasks')
lc = collections.defaultdict(lambda: [0, 0])
for r in runs:
    if r['agent'] in AG and tasks[r['task']]['shape'] > 1 and r['placed']:
        k = (r['family'][:6], r['agent'], len(r['final']), 'shape=%d' % tasks[r['task']]['shape'])
        lc[k][0] += r['passed']; lc[k][1] += 1
for k in sorted(lc):
    print(k, '%d/%d' % tuple(lc[k]))
