"""Passes, declines and unused steps by the number of items of the task, for the agents named.

The number of items of a task is the number of cart lines of the runs that passed it by ordering (build_runs.py);
a task nobody passed takes the commonest line count of the orders placed, and 0 lines counts as one item. The step
limit of a task is the largest step count any harvested run of it reached. Runs the validator stopped (no order and
no decline) are counted apart: they are not in the steps-left figures.

usage: python3 -I -B by_items.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import statistics
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
lim = collections.defaultdict(int)
for r in runs:
    lim[(r['race'], r['task'])] = max(lim[(r['race'], r['task'])], r['steps'])
bucket = lambda r: min(max(r['items'], 1), 4)
label = {1: '1', 2: '2', 3: '3', 4: '4+'}


def table(title, pred):
    print(f'== {title} ==')
    print(f"   items tasks | " + ' | '.join(f"{a + ': pass/runs, declined, stopped, steps left (median), 10+ left':^62s}" for a in agents))
    tot = {a: [0, 0] for a in agents}
    for k in (1, 2, 3, 4):
        tasks = {(r['race'], r['task']) for r in runs if bucket(r) == k and pred(r)}
        if not tasks:
            continue
        cells = []
        for a in agents:
            g = [r for r in runs if r['agent'] == a and (r['race'], r['task']) in tasks]
            if not g:
                cells.append(f"{'-':^62s}")
                continue
            done = [r for r in g if r['term'] in ('placed_order', 'declined')]
            left = [lim[(r['race'], r['task'])] - r['steps'] for r in done]
            tot[a][0] += sum(r['passed'] for r in g)
            tot[a][1] += len(g)
            cells.append(f"{sum(r['passed'] for r in g):3d}/{len(g):<3d} ({100 * sum(r['passed'] for r in g) / len(g):3.0f}%)  decl {sum(r['term'] == 'declined' for r in g):3d}  stopped {len(g) - len(done):2d}  left {statistics.median(left) if left else 0:5.1f}  {100 * sum(x >= 10 for x in left) / max(len(left), 1):3.0f}%   ")
        print(f"   {label[k]:5s} {len(tasks):5d} | " + ' | '.join(f'{c:62s}' for c in cells))
    print('   all         | ' + ' | '.join(f"{f'{tot[a][0]:3d}/{tot[a][1]:<3d}':62s}" for a in agents))
    print()


table(f'races {races}, all worlds', lambda r: True)
table('worlds with a budget of two messages', lambda r: r['budget'] == 2)
table('worlds with a budget of three messages', lambda r: r['budget'] == 3)
for n in races:
    table(f'race {n}', lambda r, n=n: r['race'] == n)
