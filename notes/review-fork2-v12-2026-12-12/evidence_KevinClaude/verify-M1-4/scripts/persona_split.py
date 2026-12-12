"""(1) Never-asked dialogue failures on the shared validator; (2) never-asked known held-back properties per run, by
persona, train vs sasu_v8 vs Star (is the v8-type excess persona-invariant?); (3) within-task single minus stacked
(width_within_task.py definitions) split by persona."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-4/scripts')
import targets as T
P = T.P
for race in (49, 50, 51):
    runs, by, held, shape, pacing = T.prep(race)
    print(f'===== race {race}')
    if race == 51:
        for name in ('train', 'sasu_v8'):
            na = T.never_asked_dialogue(runs, by, held, name, validator='5CAQAgXx')
            print(f'   shared validator 5CAQAgXx {name:8s} dialogue {na["dialogue"]} never {na["never"]}')
    for name in T.AGENTS[race]:
        for part in ('pacing', 'no pacing'):
            mine = [r for r in runs if r['agent'] == name and shape[r['task']] == 'several' and held[r['task']] and pacing[r['task']] == (part == 'pacing')]
            nev = []; nev_any = 0
            for r in mine:
                asked = set().union(*[P.asked_properties(m) for m, _ in r['pairs']]) if r['pairs'] else set()
                k = len(held[r['task']] - asked)
                nev.append(k / len(held[r['task']])); nev_any += k > 0
            if mine:
                print(f'   {name:8s} {part:9s} runs with known held-back {len(mine):3d}: share of known held-back never named {sum(nev) / len(nev):4.0%}; runs leaving one unnamed {nev_any}')
    # within-task width split by persona
    res = collections.defaultdict(list); cnt = collections.defaultdict(collections.Counter)
    for t, g in by.items():
        if shape[t] != 'several' or not held[t]:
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
        if groups['single'] and groups['stacked']:
            def rates(rs):
                return (sum(len(r['heard'] & held[t]) / len(held[t]) for r in rs) / len(rs), sum(r['passed'] for r in rs) / len(rs))
            a, b = rates(groups['single']), rates(groups['stacked'])
            for k in ('all', 'pacing tasks' if pacing[t] else 'no-pacing tasks'):
                res[k].append((a[0] - b[0], a[1] - b[1])); cnt[k]['tasks'] += 1
                cnt[k]['single runs'] += len(groups['single']); cnt[k]['stacked runs'] += len(groups['stacked'])
    for k in ('all', 'pacing tasks', 'no-pacing tasks'):
        d = res[k]
        print(f'   within-task {k:16s} {dict(cnt[k])} single minus stacked: heard {sum(x[0] for x in d) / len(d):+.1%}, passed {sum(x[1] for x in d) / len(d):+.1%}')
