"""Failed orders after hearing, part 2: what the same tasks gave the other agents.

My decline record compared rates over runs that heard a held-back requirement: in race 54, `train`'s heard runs on
tasks with a passing order failed by ordering in 8 of 28, the source's in 3 of 23, the best five's in 16 of 123. Which
runs hear a requirement differs by agent and task, so this pairs the runs instead. For each run of `train`, the source
and the best five that heard a requirement (`ref` reveals left out) and then ordered and failed, on a task with a
passing order, it takes the pass rate of the other agents on the same task:
  - for `train`'s runs: the source's two runs and the best five's ten (all of them, heard or not);
  - for the source's: `train`'s two and the best five's ten;
  - for the best five's: `train`'s two and the source's two.
The sum over a group's failed runs is the number of passes agents like the comparison would have made on those tasks.
For race 54, `train`'s runs are listed one by one, with the field's result on each task. Read only: the builder's v21
replay folders.

usage: python3 -I -B f2_paired.py REPO_ROOT WORK_ROOT RACE [RACE ...]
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

GROUPS = ('train', 'sasu_v8', 'best five')
totals = collections.defaultdict(float)
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    located = set()
    runs = collections.defaultdict(list)
    for e in eps:
        b = e['body']
        if not b:
            continue
        if b.get('passed') and b.get('termination_code') == 'placed_order':
            located.add(b['task_id'])
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else 'field'
        heard = False
        for x in E.calls_of(b):
            if x['role'] == 'ask':
                obs = E.unwrap(x['obs'])
                reply = obs.get('value') if isinstance(obs, dict) else obs
                p = parsed.get((b['task_id'], reply)) if isinstance(reply, str) else None
                heard = heard or bool(p and not p.get('ref'))
        runs[(b['task_id'], group)].append({'val': e['val'][:6], 'passed': bool(b.get('passed')), 'heard': heard,
                                             'end': b.get('termination_code'), 'cat': b.get('failure_category')})
    rate = lambda t, g: (sum(r['passed'] for r in runs[(t, g)]), len(runs[(t, g)]))
    compare = {'train': ('sasu_v8', 'best five'), 'sasu_v8': ('train', 'best five'), 'best five': ('train', 'sasu_v8')}
    line = []
    for g in GROUPS:
        failed = [(t, r) for (t, gg), rs in runs.items() if gg == g and t in located for r in rs
                  if r['heard'] and r['end'] == 'placed_order' and not r['passed']]
        sums = {}
        for other in compare[g]:
            s = 0.0
            for t, _ in failed:
                won, n = rate(t, other)
                s += won / n if n else 0.0
            sums[other] = s
            totals[(g, other)] += s
        totals[(g, 'failed')] += len(failed)
        line.append(f'{g}: {len(failed)} failed orders after hearing; ' + ', '.join(f'{o} would pass {v:.1f}' for o, v in sums.items()))
    print(f'race {race}: ' + ' | '.join(line))
    if race == 54:
        print('   train\'s failed orders after hearing, one by one (same task: train\'s other run; source; best five; the other agents)')
        for (t, g), rs in sorted(runs.items()):
            if g != 'train' or t not in located:
                continue
            for r in rs:
                if r['heard'] and r['end'] == 'placed_order' and not r['passed']:
                    other = [x for x in rs if x is not r]
                    show = lambda tg: '{} of {}'.format(*rate(t, tg))
                    print(f'      {t} {r["val"]} {r["cat"]}: train\'s other run {"passed" if any(x["passed"] for x in other) else "failed"}; '
                          f'source {show("sasu_v8")}; best five {show("best five")}; others {show("field")}')
    del eps
print('all races: ' + ' | '.join(f'{g}: {int(totals[(g, "failed")])} failed orders after hearing; '
                                 + ', '.join(f'{o} would pass {totals[(g, o)]:.1f}' for o in (('sasu_v8', 'best five') if g == 'train' else ('train', 'best five') if g == 'sasu_v8' else ('train', 'sasu_v8')))
                                 for g in GROUPS))
