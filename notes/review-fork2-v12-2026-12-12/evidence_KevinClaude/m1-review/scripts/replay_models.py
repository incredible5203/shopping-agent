"""Do M1's two dialects bracket the races? Replay the field's recorded several-item questions through shopper models
and compare the within-task 'single minus stacked' difference in points heard with the race's own replies.

Points: item-matched held-back (property, category) pairs of the task (subjects.py). A run's message sequence is fixed
(recorded); each model gives each message a probability of drawing out each point; a point is heard in a run with
probability 1 - prod(1 - p). Observed: the point's property was stated to the run (requirement reply).

Models:
 plan_pacing   : M1 draft. Subjects = points + known decoys named (decoys known only where the task's no-subject pool
                 is no-preference). 2+ subjects -> pacing (nothing); exactly 1 -> a point is answered; 0 -> nothing.
 plan_one      : M1 draft. 1+ subjects -> the first-listed subject is answered (non-subjects transparent).
 persona       : per-task persona read from the race record (pacing pool present; no-subject pool). Pacing persona and
                 2+ properties -> pacing with probability PACE; otherwise the first-listed property decides: a point
                 listed first is answered with probability FIRST; a point after k other properties with (1 - Q)^k.
                 Rates fitted on races 49 + 50 (fit printed), race 51 is the hold-out.
Runs are 'single'/'stacked' as in width_within_task.py (>= 2/3 single / <= 1/3 single property questions).
"""
import collections, pickle, sys, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
P = C.P

def fit():
    """FIRST, Q (by no-subject pool) and PACE from races 49+50 several-item questions."""
    first = [0, 0]; later = collections.defaultdict(lambda: [0.0, 0])
    pace = [0, 0]
    for race in (49, 50):
        runs, tasks = ST.prepare(race)
        pers = PM.persona_of(runs)
        for r in runs:
            task = tasks[r['task']]
            if task['shape'] != 'several':
                continue
            p = pers.get(r['task'], ('nopref', False))
            for asks, (kind, props) in zip(r['asks'], r['rc']):
                f = ST.flat(asks)
                if not f:
                    continue
                st = [ST.status(task, q, iw) for q, iw in f]
                if p[1] and len(f) >= 2:
                    pace[0] += 1; pace[1] += kind == 'pacing'
                    continue
                if st.count('point') != 1:
                    continue
                j = st.index('point')
                rep, at = ST.reply_of(kind, props, f)
                ok = rep == 'answered' and at == j
                if j == 0:
                    first[0] += 1; first[1] += ok
                else:
                    later[p[0]][0] += 1; later[p[0]][1] += 0  # placeholder
                    later[(p[0], j)][0] += ok; later[(p[0], j)][1] += 1
    FIRST = first[1] / first[0]
    PACE = pace[1] / pace[0]
    Q = {}
    for base in ('confused', 'nopref'):
        # maximum-likelihood q for answered ~ (1-q)^k
        best, bq = None, None
        for qi in range(1, 100):
            q = qi / 100
            ll = 0.0
            import math
            for (b, k), (ok, n) in [(k, v) for k, v in later.items() if isinstance(k, tuple)]:
                if b != base:
                    continue
                pk = FIRST * (1 - q) ** k
                ll += ok * math.log(max(pk, 1e-9)) + (n - ok) * math.log(max(1 - pk, 1e-9))
            if best is None or ll > best:
                best, bq = ll, q
        Q[base] = bq
    return FIRST, PACE, Q

def p_point(model, st, f, idx, persona, decoys_known, rates):
    """probability that the message draws out the point at position idx."""
    FIRST, PACE, Q = rates
    if model in ('plan_pacing', 'plan_one'):
        subj = [i for i, s in enumerate(st) if s == 'point' or (decoys_known and s == 'decoy')]
        if not subj:
            return 0.0
        if model == 'plan_pacing':
            return 1.0 if len(subj) == 1 and subj[0] == idx else 0.0
        return 1.0 if subj[0] == idx else 0.0
    base, pacing = persona
    pp = 1.0
    if pacing and len(f) >= 2:
        pp = 1 - PACE
    return pp * FIRST * (1 - Q[base]) ** idx

def run_race(race, rates):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    by = C.by_task(runs)
    out = collections.defaultdict(list)
    for t, g in by.items():
        task = tasks[t]
        if task['shape'] != 'several' or not task['cats']:
            continue
        persona = pers.get(t, ('nopref', False))
        decoys_known = persona[0] == 'nopref'
        pts = sorted(task['cats'])          # properties with a known item category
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
                            miss *= 1 - p_point(model, st, f, idx, persona, decoys_known, rates)
                            break
                tot += 1 - miss
            return tot / len(pts)
        for model in ('observed', 'plan_pacing', 'plan_one', 'persona'):
            a = statistics.mean(heard(r, model) for r in groups['single'])
            b = statistics.mean(heard(r, model) for r in groups['stacked'])
            out[(model, 'all')].append(a - b)
            out[(model, 'pacing tasks' if persona[1] else 'no-pacing tasks')].append(a - b)
    return out

if __name__ == '__main__':
    rates = fit()
    print(f'fitted on races 49+50 several-item questions: point first answered {rates[0]:.2f}; pacing persona, stacked -> pacing {rates[1]:.2f}; '
          f'capture per earlier property q = {rates[2]}')
    for race in (49, 50, 51):
        out = run_race(race, rates)
        print(f'== race {race}{" (hold-out)" if race == 51 else ""}: single minus stacked, share of item-matched points heard (mean over tasks)')
        for part in ('all', 'pacing tasks', 'no-pacing tasks'):
            row = []
            for model in ('observed', 'plan_pacing', 'plan_one', 'persona'):
                d = out.get((model, part))
                row.append(f'{model} {statistics.mean(d):+.0%}' if d else f'{model} n/a')
            n = len(out.get(('observed', part), []))
            print(f'   {part:16s} tasks {n:3d}: ' + ' | '.join(row))
