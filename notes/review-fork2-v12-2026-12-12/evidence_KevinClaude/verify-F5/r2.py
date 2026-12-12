"""R2 verification (run level): in several-item tasks with held-back properties, runs whose second property question
names another item than the first (breadth) against the same item (depth). Outcomes: share of the task's held-back
properties heard; pass. Estimators: pooled, task FE (the plan's within-task design), agent FE, agent + task FE,
agent x task FE; MH strata. Also the treatment's variance decomposition, and a check of what drives the pooled gap.
"""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5')
import common as C  # noqa: E402


def rows_for(race):
    runs, by, several, held = C.prepare(race)
    rows = []
    for r in runs:
        t = r['task']
        if not several[t] or not held[t]:
            continue
        qs = [(m, a) for (m, _), a in zip(r['pairs'], r['asked']) if a]
        if len(qs) < 2:
            continue
        w0, w1 = C.item_of(qs[0][0]), C.item_of(qs[1][0])
        if not w0 or not w1:
            continue
        rows.append({'agent': r['agent'], 'task': t, 'run': id(r), 'breadth': 0 if (w0 & w1) else 1,
                     'share': len(r['heard'] & held[t]) / len(held[t]), 'pass': int(r['passed']),
                     'nmsg': len(r['pairs'])})
    return rows, runs, several, held


def main():
    for race in (49, 50, 51):
        rows, runs, several, held = rows_for(race)
        b = [x for x in rows if x['breadth']]
        d = [x for x in rows if not x['breadth']]
        print(f'== race {race}: runs {len(rows)} (breadth {len(b)}, depth {len(d)}); tasks {len({x["task"] for x in rows})}')
        for k in ('share', 'pass'):
            print(f'   pooled {k}: breadth {sum(x[k] for x in b) / len(b):.1%} vs depth {sum(x[k] for x in d) / len(d):.1%}')
        for k in ('share', 'pass'):
            print(C.report(rows, 'breadth', k, f'outcome {k}'))
        parts = [f'{n} {C.r2(rows, "breadth", C.FK[n]):.1%}' for n in ('agent', 'task', 'agent+task', 'agent x task')]
        print('   R2 of breadth explained by: ' + '; '.join(parts))
        # where are the depth runs? tasks with depth runs, and their field pass rate
        bytask = collections.defaultdict(list)
        for x in rows:
            bytask[x['task']].append(x)
        mixed = [t for t, xs in bytask.items() if 0 < sum(x['breadth'] for x in xs) < len(xs)]
        alld = [t for t, xs in bytask.items() if sum(x['breadth'] for x in xs) == 0]
        allb = [t for t, xs in bytask.items() if sum(x['breadth'] for x in xs) == len(xs)]
        def pr(ts):
            xs = [x for t in ts for x in bytask[t]]
            return f'{len(ts)} tasks, {len(xs)} runs, pass {sum(x["pass"] for x in xs) / max(1, len(xs)):.1%}'
        print(f'   tasks mixed: {pr(mixed)}; all depth: {pr(alld)}; all breadth: {pr(allb)}')
        dt = collections.Counter(x['task'] for x in d)
        top = dt.most_common(5)
        print('   depth runs concentrated: top-5 tasks hold %d of %d depth runs: %s' % (
            sum(n for _, n in top), len(d), ', '.join(f'{t}:{n}/{len(bytask[t])} (task pass {sum(x["pass"] for x in bytask[t]) / len(bytask[t]):.0%})' for t, n in top)))


if __name__ == '__main__':
    main()
