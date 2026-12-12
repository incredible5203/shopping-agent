"""width_within_task.py's comparison (single minus stacked runs on the same several-item task), split by the task's
persona (pacing pool present or not; confused or nopref pool). Same definitions as the repo tool: a run is 'single' if
>= 2/3 of its property questions name one property, 'stacked' if <= 1/3; held-back = property heard in >= 2 runs.
Also reports point-level (item-matched) heard shares."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
P = C.P
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    by = C.by_task(runs)
    res = collections.defaultdict(list)
    cnt = collections.defaultdict(collections.Counter)
    for t, g in by.items():
        task = tasks[t]
        if task['shape'] != 'several' or not task['held']:
            continue
        held = task['held']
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
        if groups['single'] and groups['stacked']:
            def rates(rs):
                return (sum(len(r['heard'] & held) / len(held) for r in rs) / len(rs), sum(r['passed'] for r in rs) / len(rs))
            a, b = rates(groups['single']), rates(groups['stacked'])
            p = pers.get(t, ('nopref', False))
            for keyname in ('all', 'pacing tasks' if p[1] else 'no-pacing tasks', f'{p[0]} pool'):
                res[keyname].append((a[0] - b[0], a[1] - b[1]))
                cnt[keyname]['single runs'] += len(groups['single'])
                cnt[keyname]['stacked runs'] += len(groups['stacked'])
    print(f'== race {race}')
    for k in ('all', 'pacing tasks', 'no-pacing tasks', 'confused pool', 'nopref pool'):
        d = res.get(k)
        if not d:
            print(f'   {k:16s} none'); continue
        print(f'   {k:16s} tasks {len(d):3d} {dict(cnt[k])}  single minus stacked: held-back heard {sum(x[0] for x in d) / len(d):+.0%}, passed {sum(x[1] for x in d) / len(d):+.0%}')
