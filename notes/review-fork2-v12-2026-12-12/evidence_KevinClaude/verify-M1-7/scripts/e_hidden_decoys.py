"""(E) Adversarial reading: M1's own task material has explicit decoys (practice-world subject lists; the replica's
SubjectShopper counts any unmeasured name as a decoy at the task's measured blocking share). If decoys are dense, the
two dialects may separate. Replay the field's recorded several-item questions with HIDDEN decoys: every recorded
property that is not a point of the task is a decoy with probability D, independently (expected values, exact):
 pacing dialect : a point is revealed only if no other listed property is a subject (no other point, no decoy);
 one dialect    : the first-listed subject is answered: a point is revealed if nothing listed before it is a subject.
Optionally with line 74's position rates on top (alone / first / later as fitted in c_replay)."""
import collections, statistics, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/scripts')
import base as B

DATA = {race: B.load(race) for race in (49, 50, 51)}


def p_msg(dialect, asks, st, idx, D, rates=None):
    others_before = [k for k in range(idx) if k != idx]
    others_all = [k for k in range(len(asks)) if k != idx]
    if dialect == 'pacing':
        if any(st[k] == 'point' for k in others_all):
            return 0.0
        nd = sum(1 for k in others_all if asks[k][0] != asks[idx][0])
        p = (1 - D) ** nd
    else:
        if any(st[k] == 'point' for k in others_before):
            return 0.0
        nd = sum(1 for k in others_before if asks[k][0] != asks[idx][0])
        p = (1 - D) ** nd
    if rates:
        pos = 'alone' if len(asks) == 1 else 'first' if idx == 0 else 'later'
        p *= rates[pos]
    return p


def run(race, D, rates=None):
    runs, by, tasks = DATA[race]
    out = collections.defaultdict(list)
    for t, g in by.items():
        task = tasks[t]
        if not task['several'] or not task['cats']:
            continue
        pts = sorted(task['cats'])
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

        def heard(r, dialect):
            if dialect == 'observed':
                return sum(p in r['heard'] for p in pts) / len(pts)
            tot = 0.0
            for p in pts:
                miss = 1.0
                for asks in r['asks']:
                    st = [B.status(task, q, iw) for q, iw in asks]
                    for idx, ((q, _), s) in enumerate(zip(asks, st)):
                        if q == p and s == 'point':
                            miss *= 1 - p_msg(dialect, asks, st, idx, D, rates)
                            break
                tot += 1 - miss
            return tot / len(pts)
        persona = 'pacing tasks' if task['pace_runs'] >= 2 else 'no-pacing tasks'
        for d in ('observed', 'pacing', 'one'):
            a = statistics.mean(heard(r, d) for r in groups['single'])
            b = statistics.mean(heard(r, d) for r in groups['stacked'])
            out[(d, 'all')].append(a - b)
            out[(d, persona)].append(a - b)
    return out


if __name__ == '__main__':
    RATES = {'first': 0.74, 'later': 0.49, 'alone': 1.0}
    for label, rates in (('literal rules', None), ('with line-74 position rates', RATES)):
        print(f'=== {label}')
        for D in (0.0, 0.2, 0.4, 0.6):
            print(f'  hidden decoy density D = {D}')
            for race in (49, 50, 51):
                out = run(race, D, rates)
                row = []
                for part in ('all', 'pacing tasks', 'no-pacing tasks'):
                    row.append(f'{part}: obs {statistics.mean(out[("observed", part)]):+.0%} pacing {statistics.mean(out[("pacing", part)]):+.0%} one {statistics.mean(out[("one", part)]):+.0%}')
                print(f'    race {race}: ' + ' || '.join(row))
