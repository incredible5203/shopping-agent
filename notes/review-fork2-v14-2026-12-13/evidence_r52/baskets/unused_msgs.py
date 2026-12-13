"""Unused shopper messages per run: (most messages any field run sent on the task, a proxy for the task's message
limit) minus messages the run sent; by agent, world, shape; and runs that left a message unused while a held-back
pair went unheard (tasks with a pass). Usage: python3 -I -B unused_msgs.py runs52.pkl"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, hear as H
D, runs, by, tasks = C.load(sys.argv[1])
held, _ = H.attach(runs, by, tasks, D['cat'])
limit = {t: max(len(r['pairs']) for r in g) for t, g in by.items()}
tab = collections.defaultdict(collections.Counter)
lst = []
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'):
        continue
    T = tasks[r['task']]
    sh = 'several' if T['shape'] > 1 else 'one' if T['shape'] == 1 else 'none-passed'
    unused = limit[r['task']] - len(r['pairs'])
    miss = held[r['task']] - r['heard_pairs']
    for key in ((r['family'][:6], sh, r['agent']), ('all', sh, r['agent']), ('all', 'all', r['agent'])):
        k = tab[key]
        k['runs'] += 1
        k['unused msgs'] += unused
        k['runs with unused'] += unused > 0
        if unused > 0 and miss and T['npass'] > 0:
            k['unused & held pair unheard'] += 1
            k['... of which passed'] += r['passed']
    if unused > 0 and miss and T['npass'] > 0 and r['agent'] in ('train', 'sasu_v8'):
        lst.append((r['agent'], r['family'][:6], sh, r['task'], r['validator'][:6], 'PASS' if r['passed'] else 'fail', f'sent {len(r["pairs"])} of {limit[r["task"]]}', r['steps'], sorted(miss)))
for k in sorted(tab):
    print(k, dict(tab[k]))
for x in sorted(lst):
    print(*x)
