"""Where one agent's passes over another's come from, in one race: for each task, the passes of the two runs of
each; on the tasks where the leader passed more, how the other's failed runs ended (declined, ordered, stopped),
their failure class, the number of items, and whether the run heard the task's held-back properties.

usage: python3 -I -B gap_anatomy.py CACHE RACE LEADER OTHER
"""
import collections
import pickle
import sys

cache, race, leader, other = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
runs = [r for r in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb')) if r['race'] == race]
by = collections.defaultdict(lambda: collections.defaultdict(list))
for r in runs:
    if r['agent'] in (leader, other):
        by[r['task']][r['agent']].append(r)


def heard(r):
    held = r['held_spread'] or set()
    if not held:
        return 'none held back'
    got = len(held & (r['heard_spread'] or set()))
    return 'heard all' if got == len(held) else 'heard some' if got else 'heard none'


gain, loss = collections.Counter(), collections.Counter()
detail = collections.Counter()
for task, g in by.items():
    a, b = g[leader], g[other]
    diff = sum(r['passed'] for r in a) - sum(r['passed'] for r in b)
    if diff > 0:
        failed = [r for r in b if not r['passed']][:diff]
        for r in failed:
            key = (r['term'], r['category'], 'items 4+' if r['items'] >= 4 else f"items {r['items']}", heard(r))
            gain[key] += 1
    elif diff < 0:
        failed = [r for r in a if not r['passed']][:-diff]
        for r in failed:
            loss[(r['term'], r['category'], 'items 4+' if r['items'] >= 4 else f"items {r['items']}", heard(r))] += 1
print(f'race {race}: {leader} {sum(r["passed"] for r in runs if r["agent"] == leader)} passes, {other} {sum(r["passed"] for r in runs if r["agent"] == other)}')
print(f'runs {leader} passed beyond {other} on the same task, by how {other}\'s run failed: {sum(gain.values())}')
for k, n in gain.most_common():
    print(f'   {n:3d}  {other} {k[0]:14s} {str(k[1]):28s} {k[2]:9s} {k[3]}')
print(f'runs {other} passed beyond {leader}: {sum(loss.values())}')
for k, n in loss.most_common():
    print(f'   {n:3d}  {leader} {k[0]:14s} {str(k[1]):28s} {k[2]:9s} {k[3]}')
for side, c in ((f'{leader} over {other}', gain), (f'{other} over {leader}', loss)):
    t = collections.Counter()
    for (term, cat, items, h), n in c.items():
        t['ended by declining' if term == 'declined' else 'stopped' if term == 'no_final_order' else 'ordered']+= n
        t[h] += n
    print(f'   {side}: ' + ', '.join(f'{k} {v}' for k, v in t.most_common()))
