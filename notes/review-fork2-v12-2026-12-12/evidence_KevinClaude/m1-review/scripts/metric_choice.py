"""Mean share of known held-back properties heard vs share of runs that heard every one, single minus stacked within
several-item tasks (width_within_task.py's run groups), for tasks with 1 and with 2+ known held-back properties."""
import collections, sys, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import stacked as ST
P = C.P
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    by = C.by_task(runs)
    out = collections.defaultdict(list)
    for t, g in by.items():
        task = tasks[t]
        held = task['held']
        if task['shape'] != 'several' or not held:
            continue
        groups = {'single': [], 'stacked': []}
        for r in g:
            widths = [len(P.asked_properties(m)) for m, _ in r['pairs']]
            widths = [w for w in widths if w]
            if not widths:
                continue
            share = sum(w == 1 for w in widths) / len(widths)
            if share >= 2 / 3:
                groups['single'].append(r)
            elif share <= 1 / 3:
                groups['stacked'].append(r)
        if not (groups['single'] and groups['stacked']):
            continue
        k = '1 known' if len(held) == 1 else '2+ known'
        def m(rs, f):
            return statistics.mean(f(r) for r in rs)
        mean_d = m(groups['single'], lambda r: len(r['heard'] & held) / len(held)) - m(groups['stacked'], lambda r: len(r['heard'] & held) / len(held))
        all_d = m(groups['single'], lambda r: held <= r['heard']) - m(groups['stacked'], lambda r: held <= r['heard'])
        pass_d = m(groups['single'], lambda r: r['passed']) - m(groups['stacked'], lambda r: r['passed'])
        out[k].append((mean_d, all_d, pass_d))
    print(f'== race {race}')
    for k in ('1 known', '2+ known'):
        d = out[k]
        if d:
            print(f'   {k:9s} tasks {len(d):3d}: single minus stacked: mean share heard {statistics.mean(x[0] for x in d):+.0%}, '
                  f'runs hearing every one {statistics.mean(x[1] for x in d):+.0%}, passed {statistics.mean(x[2] for x in d):+.0%}')
