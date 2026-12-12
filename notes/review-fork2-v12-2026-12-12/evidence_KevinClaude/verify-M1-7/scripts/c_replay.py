"""(C) Replay the field's recorded several-item questions through the v13 draft's M1 shopper, two readings:
 literal  : the draft's reply rules (plan lines 64-73): a message with exactly one subject reveals it if it is a point;
            2+ subjects -> 'pacing' dialect: nothing; 'one' dialect: the first-listed subject is answered.
 position : the same plus plan line 74, 'reveal rates by position calibrated': a lone-subject point is revealed with a
            rate by its position (alone / first of several / later), fitted on races 49+50 several-item questions that
            named exactly one point; race 51 is the hold-out. In the 'one' dialect the first-listed subject gets the
            rate of its position.
Subjects: item-matched points; decoys either none (D0) or the task's never-held properties that drew a no-preference
reply when asked alone in >= 2 runs (D1).
Metric (as width_within_task.py / analysis section 5): per several-item task with known points and both kinds of run,
single minus stacked in the share of the task's points heard (observed: the property was stated to the run; models:
1 - prod(1 - p) over the run's recorded messages), averaged over tasks. Split by task persona (pacing replies in >= 2
runs of the task)."""
import collections, statistics, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/scripts')
import base as B

DATA = {race: B.load(race) for race in (49, 50, 51)}


def decoys_of(runs_of_task, task):
    c = collections.Counter()
    for r in runs_of_task:
        for asks, (kind, _) in zip(r['asks'], r['rc']):
            if len(asks) == 1 and kind == 'no preference':
                c[asks[0][0]] += 1
    return {p for p, n in c.items() if n >= 2 and p not in task['held']}


def fit(include_pacing=True):
    c = collections.defaultdict(lambda: [0, 0])
    for race in (49, 50):
        runs, by, tasks = DATA[race]
        for r in runs:
            task = tasks[r['task']]
            if not task['several']:
                continue
            for asks, (kind, props) in zip(r['asks'], r['rc']):
                if not asks:
                    continue
                st = [B.status(task, p, iw) for p, iw in asks]
                if st.count('point') != 1:
                    continue
                if kind == 'pacing' and not include_pacing:
                    continue
                j = st.index('point')
                k = 'alone' if len(asks) == 1 else 'first' if j == 0 else 'later'
                c[k][0] += 1
                c[k][1] += B.answered(kind, props, asks[j][0])
    return {k: v[1] / v[0] for k, v in c.items()}, {k: v[0] for k, v in c.items()}


def p_msg(model, dialect, asks, st, idx, dec, rates):
    subj = [i for i, (s, (p, _)) in enumerate(zip(st, asks)) if s == 'point' or p in dec]
    if idx not in subj:
        return 0.0
    if len(subj) >= 2:
        if dialect == 'pacing' or subj[0] != idx:
            return 0.0
    if model == 'literal':
        return 1.0
    pos = 'alone' if len(asks) == 1 else 'first' if idx == 0 else 'later'
    return rates[pos]


def run(race, rates, decoy_mode):
    runs, by, tasks = DATA[race]
    out = collections.defaultdict(list)
    two = collections.Counter()
    for t, g in by.items():
        task = tasks[t]
        if not task['several'] or not task['cats']:
            continue
        dec = decoys_of(g, task) if decoy_mode == 'D1' else set()
        pts = sorted(task['cats'])
        for r in g:
            for asks in r['asks']:
                st = [B.status(task, p, iw) for p, iw in asks]
                if 'point' in st:
                    nsub = sum(1 for s, (p, _) in zip(st, asks) if s == 'point' or p in dec)
                    two['questions naming a point'] += 1
                    two['of which 2+ subjects'] += nsub >= 2
        groups = {'single': [], 'stacked': []}
        for r in g:
            w = [x for x in r['widths'] if x]
            if not w:
                continue
            share = sum(x == 1 for x in w) / len(w)
            if share >= 2 / 3:
                groups['single'].append(r)
            elif share <= 1 / 3:
                groups['stacked'].append(r)
        if not (groups['single'] and groups['stacked']):
            continue

        def heard(r, model, dialect):
            if model == 'observed':
                return sum(p in r['heard'] for p in pts) / len(pts)
            tot = 0.0
            for p in pts:
                miss = 1.0
                for asks in r['asks']:
                    st = [B.status(task, q, iw) for q, iw in asks]
                    for idx, ((q, _), s) in enumerate(zip(asks, st)):
                        if q == p and s == 'point':
                            miss *= 1 - p_msg(model, dialect, asks, st, idx, dec, rates)
                            break
                tot += 1 - miss
            return tot / len(pts)
        persona = 'pacing tasks' if task['pace_runs'] >= 2 else 'no-pacing tasks'
        for name, model, dialect in (('observed', 'observed', None), ('lit_pacing', 'literal', 'pacing'), ('lit_one', 'literal', 'one'),
                                     ('pos_pacing', 'position', 'pacing'), ('pos_one', 'position', 'one')):
            a = statistics.mean(heard(r, model, dialect) for r in groups['single'])
            b = statistics.mean(heard(r, model, dialect) for r in groups['stacked'])
            out[(name, 'all')].append(a - b)
            out[(name, persona)].append(a - b)
    return out, two


if __name__ == '__main__':
    for incl in (True, False):
        rates, ns = fit(incl)
        print(f'position rates fitted on races 49+50 several-item one-point questions ({"pacing replies count as non-reveals" if incl else "pacing replies excluded"}):',
              {k: f'{v:.2f} (n={ns[k]})' for k, v in rates.items()})
        for decoy_mode in ('D0', 'D1'):
            print(f'--- decoys {decoy_mode}')
            for race in (49, 50, 51):
                out, two = run(race, rates, decoy_mode)
                print(f'  race {race}{" (hold-out)" if race == 51 else ""}: questions naming a point {two["questions naming a point"]}, with 2+ subjects {two["of which 2+ subjects"]}'
                      f' ({two["of which 2+ subjects"] / max(two["questions naming a point"], 1):.0%})')
                for part in ('all', 'pacing tasks', 'no-pacing tasks'):
                    n = len(out.get(('observed', part), []))
                    row = ' | '.join(f'{m} {statistics.mean(out[(m, part)]):+.1%}' for m in ('observed', 'lit_pacing', 'lit_one', 'pos_pacing', 'pos_one') if out.get((m, part)))
                    print(f'     {part:16s} tasks {n:3d}: {row}')
