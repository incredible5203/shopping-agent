"""Claim C: replay the field's recorded several-item questions through shopper models; compare the within-task
'single minus stacked' difference in points heard with what the race replied. Own parser/classes/points.

Runs: 'single' if >= 2/3 of its property questions name one property, 'stacked' if <= 1/3 (own parser).
Observed (as in the review): share of the task's item-matched points whose property a requirement reply stated.
Observed-matched (fairness variant): only statements in reply to a message that asked the point for its item.
Models (each message's probability of drawing out each point; a point heard = 1 - prod(1 - p)):
  draft_pacing: subjects = item-matched points; 2+ subjects -> nothing; exactly one -> answered.
  draft_one:    the first-listed subject (point) answered; non-points transparent.
  cal_pacing / cal_one: as above, but the point's draw uses pooled position rates A/F/L fitted on races 49+50.
  hidden:       each earlier non-point property is a hidden subject with probability D (one capture kills the point);
                pacing persona: a question with 2+ subjects (incl. hidden) gets pacing with probability PI.
                D, PI fitted on races 49+50 (grid), race 51 held out.
"""
import sys, collections, statistics, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V

DATA = {}
def data(race):
    if race not in DATA:
        runs, by, shp, sp = V.build(race)
        tasks = V.task_table(runs, by, shp)
        DATA[race] = (runs, by, tasks)
    return DATA[race]

def msgs_of(r, task):
    out = []
    for asks, ce in zip(r['asks'], r['cls']):
        if not asks:
            continue
        st = [V.status(task, p, iw) for p, iw in asks]
        out.append((asks, st, ce))
    return out

def fit_rates():
    c = collections.defaultdict(lambda: [0, 0])
    for race in (49, 50):
        runs, by, tasks = data(race)
        for r in runs:
            task = tasks[r['task']]
            if task['shape'] != 'several':
                continue
            for asks, st, ce in msgs_of(r, task):
                pts = [i for i, (s, h) in enumerate(st) if s == 'point']
                if len(pts) != 1:
                    continue
                j = pts[0]
                k = 'A' if len(asks) == 1 else ('F' if j == 0 else 'L')
                c[k][0] += 1; c[k][1] += V.answered(ce, st[j][1])
    return {k: v[1] / v[0] for k, v in c.items()}

def p_hidden(st, idx, pacing, D, PI):
    before = st[:idx]
    if any(s == 'point' for s, _ in before):
        return 0.0
    k = sum(1 for s, _ in before)               # earlier non-point properties
    m_after = len(st) - idx - 1
    other_pts = sum(1 for s, _ in st[idx + 1:] if s == 'point')
    survive = (1 - D) ** k
    if not pacing:
        return survive
    # P(no other subject at all) -> answered; else pacing with PI, otherwise first-listed rule
    non_pts_after = m_after - other_pts
    if other_pts:
        return survive * (1 - PI)
    p_none_after = (1 - D) ** non_pts_after
    return survive * (p_none_after + (1 - p_none_after) * (1 - PI))

def fit_hidden():
    rows = []
    for race in (49, 50):
        runs, by, tasks = data(race)
        for r in runs:
            task = tasks[r['task']]
            if task['shape'] != 'several':
                continue
            pacing = task['pacing_n'] >= 3
            for asks, st, ce in msgs_of(r, task):
                for i, (s, h) in enumerate(st):
                    if s == 'point':
                        rows.append((st, i, pacing, V.answered(ce, h)))
    best = None
    for di in range(0, 100, 5):
        for pi in range(0, 100, 5):
            D, PI = di / 100, pi / 100
            ll = 0.0
            for st, i, pacing, ok in rows:
                p = min(max(0.99 * p_hidden(st, i, pacing, D, PI), 1e-6), 1 - 1e-6)
                ll += math.log(p if ok else 1 - p)
            if best is None or ll > best[0]:
                best = (ll, D, PI)
    return best[1], best[2]

def p_model(model, st, idx, pacing, R, D, PI, nprops):
    pts = [i for i, (s, h) in enumerate(st) if s == 'point']
    if model.startswith('draft') or model.startswith('cal'):
        if model.endswith('pacing') and len(pts) >= 2:
            return 0.0
        if pts[0] != idx:
            return 0.0
        if model.startswith('draft'):
            return 1.0
        return R['A'] if nprops == 1 else (R['F'] if idx == 0 else R['L'])
    if model == 'hidden':
        return 0.99 * p_hidden(st, idx, pacing, D, PI)
    raise ValueError(model)

MODELS = ('draft_pacing', 'draft_one', 'cal_pacing', 'cal_one', 'hidden')

def replay(race, R, D, PI):
    runs, by, tasks = data(race)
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
            if share >= 2 / 3:
                groups['single'].append(r)
            elif share <= 1 / 3:
                groups['stacked'].append(r)
        if not (groups['single'] and groups['stacked']):
            continue
        def heard(r, model):
            ms = msgs_of(r, task)
            if model == 'observed':
                said = set()
                for kind, props, pcs in r['cls']:
                    if kind == 'requirement':
                        said |= props | {p for p, _ in pcs}
                return sum(any(p == s or p in s for s in said) for p in pts) / len(pts)
            if model == 'observed_matched':
                got = set()
                for asks, st, ce in ms:
                    for i, (s, h) in enumerate(st):
                        if s == 'point' and V.answered(ce, h):
                            got.add(h)
                return len(got & set(pts)) / len(pts)
            tot = 0.0
            for p in pts:
                miss = 1.0
                for asks, st, ce in ms:
                    for i, (s, h) in enumerate(st):
                        if s == 'point' and h == p:
                            miss *= 1 - p_model(model, st, i, pacing, R, D, PI, len(asks))
                            break
                tot += 1 - miss
            return tot / len(pts)
        for model in ('observed', 'observed_matched') + MODELS:
            a = statistics.mean(heard(r, model) for r in groups['single'])
            b = statistics.mean(heard(r, model) for r in groups['stacked'])
            out[(model, 'all')].append(a - b)
            out[(model, 'pacing' if pacing else 'no pacing')].append(a - b)
    return out

if __name__ == '__main__':
    R = fit_rates()
    D, PI = fit_hidden()
    print('pooled position rates (races 49+50):', {k: round(v, 2) for k, v in R.items()}, f'| hidden-subject fit: D={D:.2f} PI={PI:.2f}')
    for race in (49, 50, 51):
        out = replay(race, R, D, PI)
        print(f'== race {race}' + (' (hold-out)' if race == 51 else ''))
        for part in ('all', 'pacing', 'no pacing'):
            n = len(out[('observed', part)])
            if not n:
                continue
            row = ' | '.join(f'{m} {statistics.mean(out[(m, part)]):+.0%}' for m in ('observed', 'observed_matched') + MODELS)
            sd = statistics.stdev(out[('observed', part)]) / math.sqrt(n) if n > 1 else float('nan')
            print(f'   {part:9s} tasks {n:3d} (obs SE {sd:.0%}): {row}')
