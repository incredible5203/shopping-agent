"""How much a race run's outcome depends on hearing the held-back need.

Each run of the race readers' records (runsN.pkl) is placed by its task's held-back properties (held_spread) and
what it heard (heard_spread): no held-back property known for the task; every one heard; some heard; none heard.
For each class: runs, and the shares passed, ended as "process requirement missed", as "request not met", and
otherwise. Printed for each agent named and for all agents together; then each agent's share of runs that heard
every held-back property, beside its passes, race by race.

usage: python3 -I -B hearing_decides.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import statistics
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))


def cls(r):
    held = r['held_spread'] or set()
    if not held:
        return 'no held-back property known'
    got = len(held & (r['heard_spread'] or set()))
    return 'every one heard' if got == len(held) else 'some heard' if got else 'none heard'


ORDER = ('no held-back property known', 'every one heard', 'some heard', 'none heard')
print(f'races {races}')
for agent in agents + ['all agents']:
    g = [r for r in runs if agent == 'all agents' or r['agent'] == agent]
    print(f'== {agent}: {len(g)} runs')
    for k in ORDER:
        x = [r for r in g if cls(r) == k]
        if not x:
            continue
        c = collections.Counter('passed' if r['passed'] else r['category'] for r in x)
        n = len(x)
        print(f"   {k:28s} {n:5d} runs: passed {c['passed'] / n:5.1%}; process requirement missed {c['process_requirement_missed'] / n:5.1%}; "
              f"request not met {c['request_not_met'] / n:5.1%}; other {(n - c['passed'] - c['process_requirement_missed'] - c['request_not_met']) / n:5.1%}")
print('\n== each agent, race by race: runs facing a held-back property; share that heard every one; passes')
for n in races:
    g = [r for r in runs if r['race'] == n]
    names = sorted({r['agent'] for r in g}, key=lambda a: -sum(r['passed'] for r in g if r['agent'] == a))
    xs, ys = [], []
    for a in names:
        x = [r for r in g if r['agent'] == a and r['held_spread']]
        share = sum(cls(r) == 'every one heard' for r in x) / max(1, len(x))
        passes = sum(r['passed'] for r in g if r['agent'] == a)
        xs.append(share)
        ys.append(passes)
        if a in agents:
            print(f'   race {n} {a:12s} facing {len(x):3d}; heard every one {share:5.1%}; passes {passes}')
    print(f'   race {n}: {len(names)} agents; share heard every one, median {statistics.median(xs):5.1%} (lowest {min(xs):5.1%}, highest {max(xs):5.1%}); '
          f'correlation with passes {statistics.correlation(xs, ys):.2f}')
