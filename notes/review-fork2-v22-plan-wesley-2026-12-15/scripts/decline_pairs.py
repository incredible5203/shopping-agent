"""`train`'s declines that the grader called `request_not_met`, paired by task with the best agents' runs: how many of
them were on tasks others passed, by task size and by how much of the step limit `train` had used.

For the review of the v22 plan draft. loss_categories.py finds that nearly all of `train`'s gap to the race's five best
agents is runs it declined where the grader says the request could be met. This asks whether those were tasks the best
agents passed (passes within reach) or tasks almost no one passed, and where in the run `train` stopped. Read only:
the builder's v21 replay folders (eps<RACE>.pkl, roles<RACE>.json).

Per race and in total:
  - `train`'s declined runs (request_not_met), and the source's;
  - for each, the passes of the best five on the same task (10 runs, two each): the sum of those rates is the passes
    `train` would have had, had it done as they did on those tasks;
  - by task size (the most lines of any passing order on the task; 0 when no one passed) and by the share of the task's
    step limit `train` had used (the limit is the largest step count of any run on the task).

usage: python3 -I -B decline_pairs.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

grand = collections.Counter()
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    runs = collections.defaultdict(list)
    passes_by_agent = collections.Counter()
    size = collections.defaultdict(int)
    limit = collections.defaultdict(int)
    for e in eps:
        b = e['body']
        if not b:
            continue
        t = b['task_id']
        runs[(e['agent'], t)].append(b)
        passes_by_agent[e['agent']] += bool(b.get('passed'))
        limit[t] = max(limit[t], b.get('step_count') or 0)
        if b.get('passed') and b.get('termination_code') == 'placed_order':
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                size[t] = max(size[t], len(E.cart_at(calls, k)))
    del eps
    best = [a for a, _ in sorted(((a, n) for a, n in passes_by_agent.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]]

    def rate(agents, t):
        got = [b for a in agents for b in runs.get((a, t), [])]
        return (sum(bool(b.get('passed')) for b in got) / len(got)) if got else 0.0

    c = collections.Counter()
    for who in ('train', 'sasu_v8'):
        for (a, t), bodies in runs.items():
            if a != who:
                continue
            for b in bodies:
                if b.get('passed') or b.get('termination_code') != 'declined' or b.get('failure_category') != 'request_not_met':
                    continue
                r = rate(best, t)
                n = size[t]
                bucket = '1 line' if n == 1 else '2 lines' if n == 2 else '3+ lines' if n >= 3 else 'no passing order'
                used = (b.get('step_count') or 0) / max(1, limit[t])
                stage = 'under 70% of the limit used' if used < 0.7 else '70% or more'
                c[(who, 'declines')] += 1
                c[(who, 'best five would pass')] += r
                c[(who, 'by size', bucket, 'declines')] += 1
                c[(who, 'by size', bucket, 'best five would pass')] += r
                c[(who, 'by stage', stage, 'declines')] += 1
                c[(who, 'by stage', stage, 'best five would pass')] += r
    for k, v in c.items():
        grand[k] += v
    print(f'race {race}: the best five {", ".join(best)}')
    for who in ('train', 'sasu_v8'):
        print(f'   {who}: declines called request_not_met {c[(who, "declines")]}; '
              f'passes the best five had on those tasks, as a rate per run {c[(who, "best five would pass")]:.1f}')
print('\nraces together:')
for who in ('train', 'sasu_v8'):
    print(f'   {who}: declines called request_not_met {grand[(who, "declines")]}; the best five\'s pass rate on those tasks, summed {grand[(who, "best five would pass")]:.1f}')
    for kind in ('by size', 'by stage'):
        keys = sorted({k[2] for k in grand if len(k) == 4 and k[0] == who and k[1] == kind})
        print(f'      {kind}: ' + '; '.join(f'{b}: declines {grand[(who, kind, b, "declines")]}, the best five would pass {grand[(who, kind, b, "best five would pass")]:.1f}' for b in keys))
