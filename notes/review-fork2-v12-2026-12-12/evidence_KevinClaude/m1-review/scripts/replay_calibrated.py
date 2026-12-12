"""The draft M1 read most favourably: race_shopper.py's noisy structure with position rates calibrated per race-level
pool (no task personas), plus the draft's 2+ subject dialects. Rates fitted on races 49 + 50 several-item questions
(pooled over personas) and replayed on the field's recorded questions; race 51 is the hold-out.
 cal_one    : first-listed point revealed with A (alone) / F (first of several) / L (after other properties).
 cal_pacing : as cal_one, but a question naming 2+ visible subjects gets pacing (nothing)."""
import collections, statistics, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
P = C.P

def fit():
    c = collections.defaultdict(lambda: [0, 0])
    for race in (49, 50):
        runs, tasks = ST.prepare(race)
        for r in runs:
            task = tasks[r['task']]
            if task['shape'] != 'several':
                continue
            for asks, (kind, props) in zip(r['asks'], r['rc']):
                f = ST.flat(asks)
                if not f:
                    continue
                st = [ST.status(task, q, iw) for q, iw in f]
                if st.count('point') != 1:
                    continue
                j = st.index('point')
                rep, at = ST.reply_of(kind, props, f)
                k = 'A' if len(f) == 1 else ('F' if j == 0 else 'L')
                c[k][0] += 1; c[k][1] += rep == 'answered' and at == j
    return {k: v[1] / v[0] for k, v in c.items()}

def p_cal(model, st, f, idx, persona, R):
    subj = [i for i, s in enumerate(st) if s == 'point' or (persona[0] == 'nopref' and s == 'decoy')]
    if model == 'cal_pacing' and len(subj) >= 2:
        return 0.0
    if subj and subj[0] != idx and st[subj[0]] == 'point':
        return 0.0
    if len(f) == 1:
        return R['A']
    return R['F'] if idx == 0 else R['L']

if __name__ == '__main__':
    R = fit()
    print('pooled rates fitted on races 49+50 several-item questions:', {k: round(v, 2) for k, v in R.items()})
    for race in (49, 50, 51):
        runs, tasks = ST.prepare(race)
        pers = PM.persona_of(runs)
        by = C.by_task(runs)
        out = collections.defaultdict(list)
        for t, g in by.items():
            task = tasks[t]
            if task['shape'] != 'several' or not task['cats']:
                continue
            persona = pers.get(t, ('nopref', False))
            pts = sorted(task['cats'])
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
            def heard(r, model):
                if model == 'observed':
                    return sum(p in r['heard'] for p in pts) / len(pts)
                tot = 0.0
                for p in pts:
                    miss = 1.0
                    for asks in r['asks']:
                        f = ST.flat(asks)
                        if not f:
                            continue
                        st = [ST.status(task, q, iw) for q, iw in f]
                        for idx, ((q, iw), s) in enumerate(zip(f, st)):
                            if q == p and s == 'point':
                                miss *= 1 - p_cal(model, st, f, idx, persona, R)
                                break
                    tot += 1 - miss
                return tot / len(pts)
            for model in ('observed', 'cal_pacing', 'cal_one'):
                a = statistics.mean(heard(r, model) for r in groups['single'])
                b = statistics.mean(heard(r, model) for r in groups['stacked'])
                out[(model, 'all')].append(a - b)
                out[(model, 'pacing tasks' if persona[1] else 'no-pacing tasks')].append(a - b)
        print(f'== race {race}{" (hold-out)" if race == 51 else ""}')
        for part in ('all', 'pacing tasks', 'no-pacing tasks'):
            row = ' | '.join(f'{m} {statistics.mean(out[(m, part)]):+.0%}' for m in ('observed', 'cal_pacing', 'cal_one'))
            print(f'   {part:16s} tasks {len(out[("observed", part)]):3d}: {row}')
