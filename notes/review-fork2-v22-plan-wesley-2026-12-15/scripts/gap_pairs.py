"""`train`'s gap to the race's five best agents, decomposed task by task: where they pass and it does not, and the reverse.

For the review of the v22 plan draft (a sizing of the plan's R7 question, not R7 itself). For every run of `train` on a
task, the best five's pass rate on the same task (their 10 runs) is the expected pass of an agent like them there.
Summed over `train`'s failed runs, that is what `train` loses where they pass; summed as (1 - rate) over `train`'s
passes, what it wins where they fail. The difference is the gap in passes. The losses are split by how `train`'s run
ended and the grader's failure category. Read only: the builder's v21 replay folders (eps<RACE>.pkl).

With --against AGENT the comparison is one agent's runs (e.g. the source, sasu_v8) instead of the best five. The best
five are chosen by their passes in the same race, so their rates on any task are biased upward (regression to the mean):
the figures against them are an upper bound; the source is the plainer comparison.

usage: python3 -I -B gap_pairs.py WORK_ROOT RACE [RACE ...] [--against AGENT]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
AGAINST = sys.argv[sys.argv.index('--against') + 1] if '--against' in sys.argv else None
if AGAINST:
    i = sys.argv.index('--against')
    sys.argv = sys.argv[:i] + sys.argv[i + 2:]
work_root = sys.argv[1]
grand = collections.Counter()
for race in [int(r) for r in sys.argv[2:]]:
    eps = pickle.load(open(os.path.join(work_root, f'v21-replay{race}', f'eps{race}.pkl'), 'rb'))
    runs = collections.defaultdict(list)
    passes = collections.Counter()
    for e in eps:
        b = e['body']
        if b:
            runs[(e['agent'], b['task_id'])].append(b)
            passes[e['agent']] += bool(b.get('passed'))
    del eps
    best = [AGAINST] if AGAINST else [a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]]
    c = collections.Counter()
    for (a, t), bodies in runs.items():
        if a != 'train':
            continue
        got = [b for x in best for b in runs.get((x, t), [])]
        rate = sum(bool(b.get('passed')) for b in got) / len(got) if got else 0.0
        for b in bodies:
            if b.get('passed'):
                c['won where the best five fail'] += 1 - rate
            else:
                end = 'declined' if b.get('termination_code') == 'declined' else 'ordered' if b.get('termination_code') == 'placed_order' else 'other end'
                c[f'lost: {end}, {b.get("failure_category")}'] += rate
                c['lost where the best five pass'] += rate
    for k, v in c.items():
        grand[k] += v
    print(f'race {race}: lost where the best five pass {c["lost where the best five pass"]:.1f}; won where they fail '
          f'{c["won where the best five fail"]:.1f}; net {c["won where the best five fail"] - c["lost where the best five pass"]:+.1f} '
          f'(train {passes["train"]}, the comparison\'s mean {sum(passes[a] for a in best) / len(best):.1f})')
print('\nraces together:')
print(f'   lost where the best five pass {grand["lost where the best five pass"]:.1f}; won where they fail {grand["won where the best five fail"]:.1f}; '
      f'net {grand["won where the best five fail"] - grand["lost where the best five pass"]:+.1f}')
for k, v in sorted(grand.items(), key=lambda kv: -kv[1]):
    if k.startswith('lost: ') and v >= 0.5:
        print(f'      {k}: {v:.1f}')
