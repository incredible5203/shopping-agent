"""Variant of replay_models.py: M1's own rule (one subject per message; 2+ subjects -> pacing in a pacing persona, else
the first-listed subject) with (a) the persona read per task and (b) hidden decoys: each asked property that is not a
point is a subject (decoy) with probability D. Decoy replies follow the task's no-subject pool. D and the pacing
probability PI are fitted on races 49 + 50 by grid search on per-message point outcomes; race 51 is the hold-out."""
import collections, math, statistics, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
import replay_models as RM
P = C.P

def p_mech(st, idx, pacing, D, PI):
    others = [i for i, s in enumerate(st) if i != idx]
    if any(st[i] == 'point' for i in others if i < idx):
        before_point = True
    else:
        before_point = False
    k = sum(1 for i in others if i < idx and st[i] != 'point')
    m = len(others)
    m_pts = sum(1 for i in others if st[i] == 'point')
    if not pacing:
        return 0.0 if before_point else (1 - D) ** k
    if m_pts:   # 2+ visible subjects
        return (1 - PI) * (0.0 if before_point else (1 - D) ** k)
    p0 = (1 - D) ** m
    return p0 + (1 - PI) * (1 - D) ** k * (1 - (1 - D) ** (m - k))

def records(races):
    rows = []
    for race in races:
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
                for idx, s in enumerate(st):
                    if s != 'point':
                        continue
                    rep, at = ST.reply_of(kind, props, f)
                    rows.append((st, idx, p[1], rep == 'answered' and at == idx))
    return rows

def fit():
    rows = records((49, 50))
    best = None
    for di in range(5, 95, 5):
        for pi in range(5, 100, 5):
            D, PI = di / 100, pi / 100
            ll = 0.0
            for st, idx, pacing, ok in rows:
                pr = min(max(p_mech(st, idx, pacing, D, PI) * 0.99, 1e-6), 1 - 1e-6)
                ll += math.log(pr if ok else 1 - pr)
            if best is None or ll > best[0]:
                best = (ll, D, PI)
    return best[1], best[2]

if __name__ == '__main__':
    D, PI = fit()
    print(f'fitted on races 49+50: decoy density D = {D:.2f}, pacing on 2+ subjects PI = {PI:.2f}')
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
                                miss *= 1 - 0.99 * p_mech(st, idx, persona[1], D, PI)
                                break
                    tot += 1 - miss
                return tot / len(pts)
            for model in ('observed', 'mech'):
                a = statistics.mean(heard(r, model) for r in groups['single'])
                b = statistics.mean(heard(r, model) for r in groups['stacked'])
                out[(model, 'all')].append(a - b)
                out[(model, 'pacing tasks' if persona[1] else 'no-pacing tasks')].append(a - b)
        print(f'== race {race}{" (hold-out)" if race == 51 else ""}')
        for part in ('all', 'pacing tasks', 'no-pacing tasks'):
            o, m = out.get(('observed', part)), out.get(('mech', part))
            print(f'   {part:16s} tasks {len(o):3d}: observed {statistics.mean(o):+.0%} | M1 rule + persona + hidden decoys {statistics.mean(m):+.0%}')
