"""The plan's literal A1 design at run level: within several-item tasks, runs that followed a candidate's pattern
against runs that did not; outcomes per run: share of the task's held-back properties heard, and pass.
Patterns:
  R3any : the run had >= 1 confused reply followed by a property question, and never re-asked a property of a
          confused question (any item);
  R3same: same population, never re-asked a property of a confused question for the same item;
  R2    : (from r2.py) second property question names another item than the first.
Estimators: unweighted mean over tasks of within-task differences (the width_within_task.py precedent), task FE,
agent + task FE, agent x task FE. Also: partial R2 of agent given task for each pattern, and adjusted R2.
"""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5')
import common as C  # noqa: E402
import r2 as R2  # noqa: E402


def task_avg(rows, dk, yk):
    by = collections.defaultdict(lambda: [[], []])
    for x in rows:
        by[x['task']][x[dk]].append(x[yk])
    ds = [sum(b) / len(b) - sum(a) / len(a) for a, b in by.values() if a and b]
    return (sum(ds) / len(ds) if ds else float('nan')), len(ds)


def agent_adjusted_task_avg(rows, dk, yk):
    """Remove agent effects estimated within task (two-way model without the treatment), then task-average."""
    y = [float(x[yk]) for x in rows]
    # agent effects from two-way FE on y alone: residual after task demeaning, regressed on agent dummies iteratively
    res = C.demean(rows, y, [lambda x: x['agent'], lambda x: x['task']])
    # agent effect = y - task-demeaned part ... simpler: y_adj = y - (agent mean of task-demeaned y)
    ty = C.demean(rows, y, [lambda x: x['task']])
    s, n = collections.defaultdict(float), collections.Counter()
    for x, v in zip(rows, ty):
        s[x['agent']] += v
        n[x['agent']] += 1
    adj = [dict(x, yadj=yy - s[x['agent']] / n[x['agent']]) for x, yy in zip(rows, y)]
    return task_avg(adj, dk, 'yadj')


def runrows(race):
    runs, by, several, held = C.prepare(race)
    rows = []
    for r in runs:
        t = r['task']
        if not several[t] or not held[t]:
            continue
        ev = 0
        reany = resame = 0
        for i in range(len(r['pairs']) - 1):
            a0 = r['asked'][i]
            if not a0 or r['cls'][i] != 'confused':
                continue
            a1 = r['asked'][i + 1]
            if not a1:
                continue
            ev += 1
            if a0 & a1:
                reany = 1
                i0, i1 = C.item_of(r['pairs'][i][0]), C.item_of(r['pairs'][i + 1][0])
                if i0 == i1 or (i0 & i1):
                    resame = 1
        if not ev:
            continue
        rows.append({'agent': r['agent'], 'task': t, 'run': id(r), 'R3any': 1 - reany, 'R3same': 1 - resame,
                     'share': len(r['heard'] & held[t]) / len(held[t]), 'pass': int(r['passed'])})
    return rows


def partial(rows, dk):
    rt = C.r2(rows, dk, C.FK['task'])
    rat = C.r2(rows, dk, C.FK['agent+task'])
    ra = C.r2(rows, dk, C.FK['agent'])
    raxt = C.r2(rows, dk, C.FK['agent x task'])
    n = len(rows)
    ka = len({x['agent'] for x in rows})
    kt = len({x['task'] for x in rows})
    kat = len({(x['agent'], x['task']) for x in rows})
    adj = lambda r, k: 1 - (1 - r) * (n - 1) / max(1, n - k)
    return (f'R2 agent {ra:.1%} (adj {adj(ra, ka):.1%}), task {rt:.1%} (adj {adj(rt, kt):.1%}), agent+task {rat:.1%} '
            f'(adj {adj(rat, ka + kt - 1):.1%}), agent x task {raxt:.1%} (adj {adj(raxt, kat):.1%}); '
            f'partial R2 of agent given task {(rat - rt) / (1 - rt):.1%}')


def main():
    for race in (49, 50, 51):
        print(f'== race {race}')
        rr = runrows(race)
        for dk in ('R3any', 'R3same'):
            n1 = sum(x[dk] for x in rr)
            print(f'  run-level {dk}: runs {len(rr)}, followed {n1}')
            for yk in ('share', 'pass'):
                ta, nt = task_avg(rr, dk, yk)
                taa, _ = agent_adjusted_task_avg(rr, dk, yk)
                vals = []
                for name in ('pooled', 'task', 'agent+task', 'agent x task'):
                    b, se, nid = C.fe(rr, dk, yk, C.FK[name], C.CL)
                    vals.append(f'{name} {b:+.1%} (SE task {se.get("task", float("nan")):.1%}, 2way {se.get("twoway", float("nan")):.1%})')
                print(f'    {yk:5s}: task-avg {ta:+.1%} over {nt} tasks; agent-adjusted task-avg {taa:+.1%}; ' + '; '.join(vals))
            print('    ' + partial(rr, dk))
        rows, *_ = R2.rows_for(race)
        print('  R2 breadth: ' + partial(rows, 'breadth'))
        for yk in ('share', 'pass'):
            ta, nt = task_avg(rows, 'breadth', yk)
            taa, _ = agent_adjusted_task_avg(rows, 'breadth', yk)
            print(f'    {yk:5s}: task-avg {ta:+.1%} over {nt} tasks; agent-adjusted task-avg {taa:+.1%}')
        import r3 as R3
        ev = R3.events(race)
        for dk in ('any', 'same'):
            print(f'  R3 message-level {dk}: ' + partial(ev, dk))
            ta, nt = task_avg(ev, dk, 'y')
            taa, _ = agent_adjusted_task_avg(ev, dk, 'y')
            print(f'    y: task-avg {ta:+.1%} over {nt} tasks; agent-adjusted task-avg {taa:+.1%}')


if __name__ == '__main__':
    main()
