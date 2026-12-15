"""How many items race tasks want: the most cart lines of any passing order, and of any placed order, per task.

For the v21 review (the cost of B3's enumeration grows with the item count). Reads the builder's v21 replay folders
(eps<RACE>.pkl and roles<RACE>.json, the roles his phase I learned and validated per world), read only.

usage: python3 -I -B race_sizes.py REPO_ROOT WORK_ROOT RACE [RACE ...]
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

for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    passing = collections.defaultdict(int)
    placed = collections.defaultdict(int)
    for e in eps:
        b = e['body']
        if not b or b.get('termination_code') != 'placed_order':
            continue
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        if k is None:
            continue
        n = len(E.cart_at(calls, k))
        placed[b['task_id']] = max(placed[b['task_id']], n)
        if b.get('passed'):
            passing[b['task_id']] = max(passing[b['task_id']], n)
    del eps
    print(f'race {race}: tasks with a passing order {len(passing)}, by their most lines: {dict(sorted(collections.Counter(passing.values()).items()))}; '
          f'tasks with a placed order {len(placed)}, by the most lines of any placed order: {dict(sorted(collections.Counter(placed.values()).items()))}')
