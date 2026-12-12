"""Alternative reading of the draft: M1 keeps race_shopper.py's calibrated structure (checks/race_shopper.py:84-101):
the pacing dialect refuses ANY question listing 2+ properties at a calibrated rate, and otherwise a point is revealed
at its position rate (alone / first / later / after another point). Rates fitted on races 49+50 several-item questions
(pooled, the draft's dialect-free reading); race 51 held out. Do the two dialects bracket the observed values?"""
import sys, collections, statistics, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
import replay as RP

def fit():
    c = collections.defaultdict(lambda: [0, 0]); pace = [0, 0]
    for race in (49, 50):
        runs, by, tasks = RP.data(race)
        for r in runs:
            task = tasks[r['task']]
            if task['shape'] != 'several':
                continue
            for asks, st, ce in RP.msgs_of(r, task):
                if len(asks) >= 2:
                    pace[0] += 1; pace[1] += ce[0] == 'pacing'
                    if ce[0] == 'pacing':
                        continue          # rates among questions not refused (race_shopper.py's convention)
                pts = [i for i, (s, h) in enumerate(st) if s == 'point']
                if not pts:
                    continue
                j = pts[0]
                k = 'A' if len(asks) == 1 else ('F' if j == 0 else 'L')
                c[k][0] += 1; c[k][1] += V.answered(ce, st[j][1])
                for j2 in pts[1:]:
                    c['P'][0] += 1; c['P'][1] += V.answered(ce, st[j2][1])
    R = {k: v[1] / v[0] for k, v in c.items()}
    R['pacing'] = pace[1] / pace[0]
    return R

def p_rs(st, idx, nprops, R, pacing_dialect):
    pts = [i for i, (s, h) in enumerate(st) if s == 'point']
    keep = (1 - R['pacing']) if (pacing_dialect and nprops >= 2) else 1.0
    if nprops == 1:
        return keep * R['A']
    if idx != pts[0]:
        return keep * R['P']
    return keep * (R['F'] if idx == 0 else R['L'])

R = fit()
print('fitted (races 49+50, several-item, pooled):', {k: round(v, 2) for k, v in R.items()})
for race in (49, 50, 51):
    runs, by, tasks = RP.data(race)
    out = collections.defaultdict(list)
    for t, g in by.items():
        task = tasks[t]
        if task['shape'] != 'several' or not task['cats']:
            continue
        pacing = task['pacing_n'] >= 3
        pts = sorted(task['cats'])
        groups = {'single': [], 'stacked': []}
        for r in g:
            widths = [len(a) for a in r['asks'] if a]
            if not widths:
                continue
            share = sum(w == 1 for w in widths) / len(widths)
            if share >= 2 / 3: groups['single'].append(r)
            elif share <= 1 / 3: groups['stacked'].append(r)
        if not (groups['single'] and groups['stacked']):
            continue
        def heard(r, model):
            ms = RP.msgs_of(r, task)
            if model == 'observed_matched':
                got = set()
                for asks, st, ce in ms:
                    for i, (s, h) in enumerate(st):
                        if s == 'point' and V.answered(ce, h): got.add(h)
                return len(got & set(pts)) / len(pts)
            tot = 0.0
            for p in pts:
                miss = 1.0
                for asks, st, ce in ms:
                    for i, (s, h) in enumerate(st):
                        if s == 'point' and h == p:
                            miss *= 1 - p_rs(st, i, len(asks), R, model == 'rs_pacing'); break
                tot += 1 - miss
            return tot / len(pts)
        for model in ('observed_matched', 'rs_pacing', 'rs_one'):
            a = statistics.mean(heard(r, model) for r in groups['single'])
            b = statistics.mean(heard(r, model) for r in groups['stacked'])
            out[(model, 'all')].append(a - b)
            out[(model, 'pacing' if pacing else 'no pacing')].append(a - b)
    print(f'== race {race}' + (' (hold-out)' if race == 51 else ''))
    for part in ('all', 'pacing', 'no pacing'):
        if out[('observed_matched', part)]:
            print(f'   {part:9s} tasks {len(out[("observed_matched", part)]):3d}: ' +
                  ' | '.join(f'{m} {statistics.mean(out[(m, part)]):+.0%}' for m in ('observed_matched', 'rs_pacing', 'rs_one')))
