"""Race 49's two replay "rescues" that v21 gains over v20: how many lines the race's passing orders hold on those tasks.

For the v21 review (finding X6). The replay counts an order as a rescue when every line it buys is a line some passing
order of the task bought; it does not ask whether the order is complete. Both rescues are v21 buying one line where v20
bought two. This prints, for each task, the line counts of every passing order and whether v21's line is among them.

usage: python3 -I -B rescue_check.py REPO_ROOT WORK_ROOT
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

work = os.path.join(work_root, 'v21-replay49')
a = pickle.load(open(os.path.join(work, 'finish_replay49_v20.pkl'), 'rb'))
b = pickle.load(open(os.path.join(work, 'finish_replay49_v21.pkl'), 'rb'))
acc = a.get('acc', {})
gained = []
for run, (passed, term, outs) in a['per_run'].items():
    y = b['per_run'][run][2][0]
    x = outs[0]
    lx, ly = set(x[1]) if len(x) > 1 else set(), set(y[1]) if len(y) > 1 else set()
    if not passed and ly and ly <= acc.get(run[0], set()) and not (lx and lx <= acc.get(run[0], set())):
        gained.append((run, sorted(lx), sorted(ly)))
eps = pickle.load(open(os.path.join(work, 'eps49.pkl'), 'rb'))
R.load(E, os.path.join(work, 'roles49.json'))
tasks = {run[0] for run, _, _ in gained}
orders = collections.defaultdict(list)
for e in eps:
    bd = e['body']
    if not bd or bd['task_id'] not in tasks or not bd.get('passed') or bd.get('termination_code') != 'placed_order':
        continue
    calls = E.calls_of(bd)
    k = E.final_buy(calls)
    if k is not None:
        orders[bd['task_id']].append(sorted(E.cart_at(calls, k)))
for run, lx, ly in gained:
    counts = collections.Counter(len(o) for o in orders[run[0]])
    print(f'{run}: v20 bought {lx}, v21 bought {ly}; passing orders on the task by their line count {dict(counts)}; '
          f'v21\'s line in a passing one-line order: {any(o == ly for o in orders[run[0]])}')
