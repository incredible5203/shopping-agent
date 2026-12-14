"""Declined runs by what the cart held at the decline, and how many steps were still left.

The cart at the decline is the last cart write read in the run: empty, short (fewer lines than the task has items)
or complete. Steps left = the task's step limit (the largest step count any harvested run of it reached) minus the
steps the run used. A decline counts as wrong when some harvested run passed the task by ordering.

usage: python3 -I -B declines.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import statistics
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
for n in races + ['all']:
    runs = []
    for k in (races if n == 'all' else [n]):
        runs += pickle.load(open(f'{cache}/runs{k}.pkl', 'rb'))
    by = collections.defaultdict(list)
    lim = collections.defaultdict(int)
    for r in runs:
        by[(r['race'], r['task'])].append(r)
        lim[(r['race'], r['task'])] = max(lim[(r['race'], r['task'])], r['steps'])
    print(f"== race{'s ' + str(races) if n == 'all' else ' ' + str(n)} ==")
    print(f"   {'agent':10s} runs declined | cart empty / short / complete | wrong declines: empty / short / complete | steps left at the decline (median): empty / short / complete | declines with 10+ steps left")
    for a in agents:
        g = [r for r in runs if r['agent'] == a]
        d = [r for r in g if r['term'] == 'declined']
        if not g:
            continue

        def state(r):
            last = dict(r['carts'][-1][2]) if r['carts'] else {}
            return 'empty' if not last else ('short' if len(last) < max(r['items'], 1) else 'complete')
        c = collections.Counter(state(r) for r in d)
        wrong = [r for r in d if any(x['passed'] and x['term'] == 'placed_order' for x in by[(r['race'], r['task'])])]
        w = collections.Counter(state(r) for r in wrong)
        left = {s: [lim[(r['race'], r['task'])] - r['steps'] for r in d if state(r) == s] for s in ('empty', 'short', 'complete')}
        med = lambda v: f'{statistics.median(v):5.1f}' if v else '    -'
        late = sum(1 for r in d if lim[(r['race'], r['task'])] - r['steps'] >= 10)
        print(f"   {a:10s} {len(g):4d} {len(d):4d}     | {c['empty']:4d} / {c['short']:4d} / {c['complete']:4d}        | {len(wrong):3d}: {w['empty']:3d} / {w['short']:3d} / {w['complete']:3d}                 | {med(left['empty'])} / {med(left['short'])} / {med(left['complete'])}                                  | {late:3d} ({100 * late / max(len(d), 1):3.0f}%)")
    print()
