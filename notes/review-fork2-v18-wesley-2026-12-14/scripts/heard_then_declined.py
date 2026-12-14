"""Race runs on tasks of several items that heard every known point: how they ended, and the declines among them.

For finding F4 of the v18 review (f4-root-cause.md). Reads runs<race>.pkl. A run heard a point when a reply that is
not a stock reply (met in fewer than five tasks of the race) holds the point's words. For each agent given: runs
that heard every known point, passes, declines, the declines with under 70% of the task's step limit used (the
limit is the largest step count any run reached on the task), the declines on a task some agent passed, and the
cart at the decline against the number of items.

usage: python3 -I -B heard_then_declined.py CACHE_DIR RACE AGENT [AGENT ...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fork2-phase1-phase2-wesley-2026-12-13', 'scripts'))
import questions as Q  # noqa: E402

cache, race, agents = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
squash = lambda s: ' '.join(str(s).lower().split())
runs = pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))
reply_tasks = collections.defaultdict(set)
for r in runs:
    for m in r['msgs']:
        reply_tasks[squash(m['reply'])].add(r['task'])
tab = collections.defaultdict(collections.Counter)
for r in runs:
    if r['shape'] == 'one' or r['agent'] not in agents:
        continue
    held = r.get('held_spread') or set()
    heard = {h for h in held if any(len(reply_tasks[squash(m['reply'])]) < 5 and Q.words(h) and Q.words(h) <= Q.words(m['reply']) for m in r['msgs'])}
    if not held or heard != set(held):
        continue
    c = tab[r['agent']]
    c['runs'] += 1
    c['passed'] += bool(r['passed'])
    if r['term'] == 'declined':
        c['declined'] += 1
        c['early'] += r['steps'] < 0.7 * r['limit']
        c['passable'] += r['task_passers'] > 0
        c['no line' if r['final_lines'] == 0 else 'short' if r['final_lines'] < r['items'] else 'whole'] += 1
print(f'race {race}, tasks of several items: runs that heard every known point')
for a in agents:
    c = tab[a]
    print(f"   {a:8s} runs {c['runs']}; passed {c['passed']}; declined {c['declined']}: with under 70% of the step limit used {c['early']}, on a task some agent passed {c['passable']};"
          f" cart at the decline: no line {c['no line']}, fewer lines than items {c['short']}, a line for every item {c['whole']}")
