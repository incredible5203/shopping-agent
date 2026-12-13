"""Are held-back points many-valued keys? For every key of every run's pre-question key table (all field agents),
class it by distinct values over carried, and give the share that are held-back points of the task.
Usage: python3 -I -B heldcard.py PKL"""
import sys, collections, pickle, re
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
from keytable import table, norm  # noqa
runs = pickle.load(open(sys.argv[1], 'rb'))
ctx = core.annotate(runs)
core.annotate_refined(runs, ctx)
res = collections.defaultdict(lambda: [0, 0])
examples = collections.defaultdict(collections.Counter)
for r in runs:
    if not r['msgs']:
        continue
    held = {norm(p) for p in r['held2']}
    tab = table(r, r['msgs'][0]['step'])
    for cat, t in tab.items():
        for k, (carried, distinct, top) in t['keys'].items():
            if carried * 2 < t['read'] or t['read'] < 3:
                continue
            cls = ('single' if distinct <= 1 else 'many-valued' if distinct >= max(3, 0.6 * carried) else 'handful')
            res[(r['world'][:6], cls)][1] += 1
            res[(r['world'][:6], cls)][0] += k in held
            res[('ALL', cls)][1] += 1
            res[('ALL', cls)][0] += k in held
            if k in held:
                examples[(r['world'][:6], cls)][k] += 1
for key in sorted(res):
    h, n = res[key]
    print(f'  {key[0]:6s} {key[1]:12s} keys {n:6d} held-back {h:5d} ({h / n:5.1%})  e.g. {dict(examples[key].most_common(6))}')
