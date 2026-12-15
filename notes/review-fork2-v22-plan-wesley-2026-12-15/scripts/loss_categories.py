"""Where `train` loses runs, by the grader's failure category, against its source and the race's best agents: a sizing
for the review of the v22 plan draft (not the plan's R7, which is the builder's).

The v22 plan puts its analysis R7 ("where `train` loses its passes") after the instrument phase, and states that its
own changes are unlikely to show a race gain. This sizes the question R7 asks, so the review can say whether the plan's
order (instruments, then R7) or the reverse is the better use of the next free step. For each race given, from the
builder's v21 replay folders (eps<RACE>.pkl; read only): per group (`train`; the source `sasu_v8`; the five agents with
the most passes, `train` and the source left out), the runs, the passes, and the runs by the grader's
`failure_category`, per agent. Then `train`'s difference from the best five's mean, by category, summed over the races.

With --by-ending each category is split by how the run ended (declined, ordered, other).

usage: python3 -I -B loss_categories.py WORK_ROOT RACE [RACE ...] [--by-ending]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
SPLIT = '--by-ending' in sys.argv
sys.argv = [a for a in sys.argv if a != '--by-ending']
work_root = sys.argv[1]
total_gap = collections.Counter()
total_runs = collections.Counter()
for race in [int(r) for r in sys.argv[2:]]:
    eps = pickle.load(open(os.path.join(work_root, f'v21-replay{race}', f'eps{race}.pkl'), 'rb'))
    by_agent = collections.defaultdict(collections.Counter)
    for e in eps:
        b = e['body']
        if not b:
            continue
        c = by_agent[e['agent']]
        c['runs'] += 1
        if b.get('passed'):
            c['passed'] += 1
        else:
            cat = str(b.get('failure_category') or b.get('termination_code') or 'none')
            end = 'declined' if b.get('termination_code') == 'declined' else 'ordered' if b.get('termination_code') == 'placed_order' else 'other end'
            c[f'{cat} ({end})' if SPLIT else cat] += 1
    del eps
    others = sorted((a for a in by_agent if a not in ('train', 'sasu_v8')), key=lambda a: -by_agent[a]['passed'])[:5]
    groups = {'train': ['train'], 'sasu_v8': ['sasu_v8'], 'best five': others}
    cats = sorted({k for a in by_agent for k in by_agent[a] if k not in ('runs', 'passed')})
    print(f'race {race}: agents {len(by_agent)}; the best five: {", ".join(f"{a} {by_agent[a]["passed"]}" for a in others)}')
    rows = {}
    for name, agents in groups.items():
        agents = [a for a in agents if a in by_agent]
        if not agents:
            continue
        n = len(agents)
        mean = {k: sum(by_agent[a][k] for a in agents) / n for k in ['runs', 'passed'] + cats}
        rows[name] = mean
        print(f'   {name:10s} runs {mean["runs"]:.0f}; passed {mean["passed"]:.1f}; ' + '; '.join(f'{k} {mean[k]:.1f}' for k in cats if mean[k]))
    if 'train' in rows and 'best five' in rows:
        gap = {k: rows['train'][k] - rows['best five'][k] for k in ['passed'] + cats}
        print('   train minus the best five (runs a category, per agent): ' + '; '.join(f'{k} {gap[k]:+.1f}' for k in ['passed'] + cats if abs(gap[k]) >= 0.5))
        for k, v in gap.items():
            total_gap[k] += v
        total_runs['races'] += 1
print(f'\nraces read {total_runs["races"]}; train minus the best five, summed over them: '
      + '; '.join(f'{k} {v:+.1f}' for k, v in sorted(total_gap.items(), key=lambda kv: kv[1])))
