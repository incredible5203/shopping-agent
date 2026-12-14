"""What a race run of v18 would cost under the validator's cap: a projection and its harder cases.

For finding F5 of the v18 review (f5-root-cause.md). The agent's part comes from recorded episodes of the build
(run folders CELL-ARM-sSEED; one arm), by the number of items of the task. The task sizes of a race come from the
cached run records of the public bodies (runs<race>.pkl; tasks of five items or more count as five). The
validator's part is added at the share the guard's formula assumes, and at two other values for comparison.

Cases, for each race: local means; every episode at its size's 90th percentile; every task of three items or more
at the light model's line; the same with every smaller task at the dearest episode recorded; every episode at the
line. Then: what one more attempt of a task adds (the validator re-runs an episode after an environment fault, up
to twice), and the share of the agent's spend that the cap leaves for spend the agent does not see.

usage: python3 -I -B run_cost_projection.py ARM RUNS_ROOT[,RUNS_ROOT] CACHE_DIR[,CACHE_DIR] RACE [RACE ...]
"""
import collections
import glob
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
arm, roots, caches, races = sys.argv[1], sys.argv[2].split(','), sys.argv[3].split(','), [int(a) for a in sys.argv[4:]]
CAP, TASKS, SHARE, LINE = 5.0, 90, 0.0067, 5.0 / 90 - 0.0067
SHARES = (('the formula\'s $0.0067 a task', 0.0067), ('every message through the whole reader chain with retries, $0.0048', 0.0048), ('one fallback call a message, $0.0005', 0.0005))
cost = collections.defaultdict(list)
seen = set()
for root in roots:
    for run in sorted(glob.glob(root.rstrip('/') + f'/*-{arm}-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            cost[min(ep['task'].count('+') + 1, 5)].append(ep.get('cost_usd') or 0)
mean = {n: sum(v) / len(v) for n, v in cost.items()}
p90 = {n: sorted(v)[int(len(v) * 0.9)] for n, v in cost.items()}
top = max(max(v) for v in cost.values())
every = [c for v in cost.values() for c in v]
print(f'{arm}: {len(every)} recorded episodes; the light line ${LINE:.4f}; the dearest episode ${top:.4f}; episodes above the line {sum(c > LINE for c in every)}')
for n in sorted(cost):
    print(f'   {n} item(s): {len(cost[n]):4d} episodes, mean ${mean[n]:.4f}, 90th percentile ${p90[n]:.4f}, dearest ${max(cost[n]):.4f}')
for race in races:
    path = next(f'{c}/runs{race}.pkl' for c in caches if os.path.exists(f'{c}/runs{race}.pkl'))
    items = {}
    for r in pickle.load(open(path, 'rb')):
        items[r['task']] = min(max(r['items'], 1), 5)
    sizes = collections.Counter(items.values())
    big = sum(v for n, v in sizes.items() if n >= 3)
    cases = [
        ('local means', sum(mean[n] * k for n, k in sizes.items())),
        ("every episode at its size's 90th percentile", sum(p90[n] * k for n, k in sizes.items())),
        ('every task of three items or more at the line', sum((LINE if n >= 3 else mean[n]) * k for n, k in sizes.items())),
        ('the same, every smaller task at the dearest episode recorded', sum((LINE if n >= 3 else top) * k for n, k in sizes.items())),
        ('every episode at the line', LINE * len(items)),
    ]
    print(f"\nrace {race}: {len(items)} tasks, by items {dict(sorted(sizes.items()))}; {big} of three items or more")
    for label, agent in cases:
        print(f'   {label:62s} agent ${agent:.2f}; with the validator at ' + '; '.join(f'${s:.4f}: ${agent + s * len(items):.2f} ({(agent + s * len(items)) / CAP:.0%})' for _, s in SHARES))
print('\nthe validator\'s share, a run of 90 tasks: ' + '; '.join(f'{label}: ${s * TASKS:.2f}' for label, s in SHARES))
print(f'one more attempt of a task adds at most ${LINE + SHARE:.4f}; with every episode at the line no further attempt fits under the cap')
print(f'at the local means of race {races[-1]} the cap is {CAP / (cases[0][1] + SHARE * TASKS):.1f} times the projected run, and {int((CAP - cases[0][1] - SHARE * TASKS) / (LINE + SHARE))} more attempts at the line would fit')
