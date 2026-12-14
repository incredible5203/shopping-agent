"""Passes by the task's step limit (under 60 steps, 60 or more) and the world's message budget, for the agents
named, and the difference from a reference agent. The step limit of a task is the largest step count any harvested
run of it reached. XING v2 sends its loop model's reasoning setting only on tasks under 60 steps.

usage: python3 -I -B by_limit.py CACHE RACES AGENT[,AGENT...] REFERENCE
"""
import collections
import pickle
import sys

cache, races, agents, ref = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(','), sys.argv[4]
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
lim = collections.defaultdict(int)
for r in runs:
    lim[(r['race'], r['task'])] = max(lim[(r['race'], r['task'])], r['steps'])
L = lambda r: lim[(r['race'], r['task'])]
rows = [('all', lambda r: True), ('budget 2', lambda r: r['budget'] == 2), ('budget 3', lambda r: r['budget'] == 3),
        ('limit under 60', lambda r: L(r) < 60), ('limit 60 or more', lambda r: L(r) >= 60),
        ('limit under 60, budget 2', lambda r: L(r) < 60 and r['budget'] == 2), ('limit under 60, budget 3', lambda r: L(r) < 60 and r['budget'] == 3),
        ('limit 60 or more, budget 2', lambda r: L(r) >= 60 and r['budget'] == 2), ('limit 60 or more, budget 3', lambda r: L(r) >= 60 and r['budget'] == 3),
        ('one item, budget 2', lambda r: r['shape'] == 'one' and r['budget'] == 2), ('one item, budget 3', lambda r: r['shape'] == 'one' and r['budget'] == 3),
        ('several items, budget 2', lambda r: r['shape'] != 'one' and r['budget'] == 2), ('several items, budget 3', lambda r: r['shape'] != 'one' and r['budget'] == 3)]
print(f"races {races}; passes / runs" + ''.join(f'; {a} - {ref}' for a in agents if a != ref))
print(f"   {'':28s} " + ' '.join(f'{a:>12s}' for a in agents) + '   ' + ' '.join(f"{a[:6] + '-' + ref[:4]:>11s}" for a in agents if a != ref))
for name, pred in rows:
    cell = {}
    for a in agents:
        g = [r for r in runs if r['agent'] == a and pred(r)]
        cell[a] = (sum(r['passed'] for r in g), len(g))
    print(f"   {name:28s} " + ' '.join(f'{cell[a][0]:5d}/{cell[a][1]:<6d}' for a in agents) + '   ' + ' '.join(f'{cell[a][0] - cell[ref][0]:+11d}' for a in agents if a != ref))
