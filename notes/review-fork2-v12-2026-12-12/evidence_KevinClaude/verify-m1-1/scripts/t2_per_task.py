"""T2. Per task: the 2+ named questions' reply classes, with the task's pacing count (all replies; and leave-out: the
task's pacing replies to messages that are NOT 2+ named questions), the task's confused/no-preference counts, and the
number of held-back properties. Tests whether the race share is a mixture of tasks (bimodal per task) or a
per-question draw (intermediate per task)."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
for race in (49, 50, 51):
    runs, by, spread, vocab, held, shape, size = B.prepare(race)
    rows = B.two_named_rows(runs, held)
    keyset = {(id(x['run']), x['i']) for x in rows}
    pac_all, pac_loo, conf, nopref = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for r in runs:
        for i, (kind, _) in enumerate(r['cls']):
            if kind == 'pacing':
                pac_all[r['task']] += 1
                if (id(r), i) not in keyset:
                    pac_loo[r['task']] += 1
            elif kind == 'confused':
                conf[r['task']] += 1
            elif kind == 'no preference':
                nopref[r['task']] += 1
    per = collections.defaultdict(collections.Counter)
    for x in rows:
        per[x['run']['task']][x['k']] += 1
    print(f'== race {race}: tasks with 2+ named questions')
    for t in sorted(per, key=lambda t: (shape[t], -sum(per[t].values()))):
        c = per[t]
        n = sum(c.values())
        print(f'   {t} {shape[t]:7s} items {size[t]} held {len(held[t]):2d}  task pacing all {pac_all[t]:3d} / leave-out {pac_loo[t]:3d}'
              f'  confused {conf[t]:3d} nopref {nopref[t]:3d}  runs {len(by[t]):3d} | 2+named {B.dist(c)}')
