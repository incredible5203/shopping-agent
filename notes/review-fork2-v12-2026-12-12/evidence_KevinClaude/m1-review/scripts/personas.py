"""Per task: which generic pools appear (confused / nopref / pacing / ack), by shape. Shows whether a several-item task
has a no-preference path at all (needed for M1's decoy rule)."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
for race in (49, 50, 51):
    runs, tasks = pickle.load(open(f'{C.CACHE}/asks{race}.pkl', 'rb'))
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        for kind, _ in r['rc']:
            per[r['task']][kind] += 1
    combos = collections.Counter()
    for t, c in per.items():
        sh = tasks[t]['shape']
        has = tuple(k for k in ('confused', 'nopref', 'pacing', 'ack') if c[k] >= 3)
        combos[(sh, has)] += 1
    print('== race', race)
    for k, v in sorted(combos.items()):
        print(f'   {k[0]:8s} pools present (>=3 replies) {str(k[1]):45s} tasks {v}')
    # several-item tasks: share of nopref replies among all generic
    sev = [t for t in per if tasks[t]['shape'] == 'several']
    tot = collections.Counter()
    for t in sev:
        tot.update(per[t])
    print('   several-item reply totals', dict(tot.most_common()))
