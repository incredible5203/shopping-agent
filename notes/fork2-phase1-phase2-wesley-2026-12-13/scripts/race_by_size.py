"""A race by the number of items its tasks want: how our line, its source and the field did at each size.

Written for the spend ceiling (v18 briefing, section 2.3): the ceiling can only matter on tasks that cost an
episode more than it allows, and those are the tasks of several items. The public bodies give no cost, so this
reads what they do give: the size of every task, the step counts, and how the runs ended.

The size of a task is the number of lines in the cart of the runs that passed it (the most common count); for a
task nobody passed, the most common count over the runs that placed an order. The final cart comes from fork_2's
role-free reader (through racedata.py); where that reads nothing, from the last call without arguments whose reply
holds one list of rows that each carry a listing id.

Parts:
  0. tasks by size and world, and how many were sized from orders alone;
  1. the step limit: the largest step count any run reached on a task, by size;
  2. by size and group: runs, passes, how the runs ended, median step count of each ending;
  3. declines on tasks of three items or more: how much of the step limit the run had used, and the cart it had
     (the last cart read: empty or never read, short of the task's size, whole); the same count of early declines
     for every agent; and the runs the validator ended (end_reason other than finished);
  4. the tasks of three items or more on which `train` declined with under 70% of the limit used: what `sasu_v8`,
     XING and all agents did on the same tasks, and the same for the other tasks of that size;
  5. with --fit ITEMS:GUESS,...: at each ceiling, the tasks whose first heavy call (the plan) fits under fork_2's
     rule  cost so far + guessed cost + STEP_ROOM x steps left <= ceiling, taking each task's largest step count as
     its limit. The guesses are the local ones (ceiling_report.py prints them); a race prompt may differ.

A run's code in part 4: P passed, D declined, O ordered and failed, X ended otherwise; then its step count.

usage: python3 -I -B race_by_size.py HARVEST_RAW CACHE_DIR RACE [--fit 1:0.021,2:0.024,...] [--used 4]
"""
import collections
import gzip
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402

raw, cache, race = sys.argv[1].rstrip('/'), sys.argv[2], int(sys.argv[3])
fit = {}
if '--fit' in sys.argv:
    fit = {int(k): float(v) for k, v in (p.split(':') for p in sys.argv[sys.argv.index('--fit') + 1].split(','))}
used_each = float(sys.argv[sys.argv.index('--used') + 1]) if '--used' in sys.argv else 4.0
STEP_ROOM, BEFORE = 0.00015, 0.002          # fork_2's constant; what an episode has spent when it plans (local median)
CEILINGS = (0.0377, 0.0489)
PID = re.compile(r'p-[0-9a-f]{12}')
R.H, R.RACES = '', {race: raw}
os.makedirs(cache, exist_ok=True)
full, _, _ = R.load(race, cache)
final = {(r['agent'], r['task'], r['validator']): len(r['final']) for r in full}


def view_rows(obs):
    if not isinstance(obs, dict):
        return None
    lists = [v for v in obs.values() if isinstance(v, list)]
    if len(lists) != 1:
        return None
    rows = lists[0]
    if not all(isinstance(r, dict) and any(isinstance(x, str) and PID.fullmatch(x) for x in r.values()) for r in rows):
        return None
    return rows


runs = []
for a in json.load(open(raw + '/race-selection.json'))['agents']:
    path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(path):
        continue
    for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
        for it in g['items']['items']:
            e = it.get('episode_result_id')
            f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
            if not (e and os.path.exists(f)):
                continue
            b = json.load(gzip.open(f))['body']
            validator = (it.get('validator_hotkey') or '')[:6]
            cart = final.get((a['agent_name'], b['task_id'], validator)) or None
            if cart is None:
                for st in b.get('interaction') or []:
                    for c in st.get('calls') or []:
                        if not (c.get('args') or {}):
                            rows = view_rows(c.get('observation'))
                            if rows is not None:
                                cart = len(rows) or None
            runs.append(dict(agent=a['agent_name'], task=b['task_id'], world=str(b.get('family'))[:8], passed=bool(b.get('passed')), term=str(b.get('termination_code')),
                             steps=b.get('step_count') or 0, cart=cart, end=b.get('end_reason')))

by_task = collections.defaultdict(list)
for r in runs:
    by_task[r['task']].append(r)
size, how = {}, {}
for t, rs in by_task.items():
    won = collections.Counter(r['cart'] for r in rs if r['passed'] and r['cart'])
    placed = collections.Counter(r['cart'] for r in rs if r['term'] == 'placed_order' and r['cart'])
    size[t], how[t] = (won.most_common(1)[0][0], 'passers') if won else (placed.most_common(1)[0][0], 'orders') if placed else (0, 'none')
world = {t: rs[0]['world'] for t, rs in by_task.items()}
sizes = sorted(set(size.values()))
print(f'race {race}: {len(runs)} runs of {len({r["agent"] for r in runs})} agents on {len(by_task)} tasks')
print('\n0. tasks by the number of items they want')
for w in sorted(set(world.values())) + ['all']:
    ts = [t for t in size if w == 'all' or world[t] == w]
    c = collections.Counter(size[t] for t in ts)
    print(f"   {w:9s} " + '  '.join(f'{n} items: {c[n]:2d} ({c[n] / len(ts):3.0%})' for n in sizes) + f"   sized from orders alone: {sum(how[t] != 'passers' for t in ts)}")

limit = {t: max(r['steps'] for r in rs) for t, rs in by_task.items()}
print('\n1. the largest step count any run reached on a task (the task\'s step limit, or less), by size')
for n in sizes:
    ls = sorted(limit[t] for t in size if size[t] == n)
    print(f'   {n} items: {len(ls):2d} tasks; smallest {ls[0]}, median {ls[len(ls) // 2]}, largest {ls[-1]};  all: {ls}')

score = collections.Counter(r['agent'] for r in runs if r['passed'])
agents = sorted({r['agent'] for r in runs}, key=lambda a: -score[a])
first = set(agents[:5])
groups = [('train', lambda a: a == 'train'), ('sasu_v8', lambda a: a == 'sasu_v8'), ('XING', lambda a: a == 'XING'),
          ('first five', lambda a: a in first), ('all', lambda a: True)]
med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
print('\n2. by size: runs, passes, how the runs ended, and the median step count of each ending')
print('   passes per agent: ' + ', '.join(f'{a} {score[a]}' for a in agents))
print(f"   {'group':11s} {'items':>5s} {'runs':>5s} {'passed':>11s} {'declined':>11s} {'ordered':>8s} {'other':>6s}   steps: {'declined':>8s} {'ordered':>8s} {'passed':>7s}")
for name, pick in groups:
    tot = collections.Counter()
    for n in sizes:
        rs = [r for r in runs if pick(r['agent']) and size[r['task']] == n]
        if not rs:
            continue
        d = [r for r in rs if r['term'] == 'declined']
        o = [r for r in rs if r['term'] == 'placed_order']
        p = [r for r in rs if r['passed']]
        print(f"   {name:11s} {n:5d} {len(rs):5d} {len(p):5d} {len(p) / len(rs):5.0%} {len(d):5d} {len(d) / len(rs):5.0%} {len(o):8d} {len(rs) - len(d) - len(o):6d}"
              f"   {'':6s} {med([r['steps'] for r in d]):8d} {med([r['steps'] for r in o]):8d} {med([r['steps'] for r in p]):7d}")
        tot.update(runs=len(rs), passed=len(p), declined=len(d))
    print(f"   {name:11s} {'all':>5s} {tot['runs']:5d} {tot['passed']:5d} {tot['passed'] / max(tot['runs'], 1):5.0%} {tot['declined']:5d} {tot['declined'] / max(tot['runs'], 1):5.0%}")

BIG = [t for t in size if size[t] >= 3]
EARLY = 0.7
print(f'\n3. declines on the {len(BIG)} tasks of three items or more: the share of the step limit used, and the cart at the end')
print(f"   {'group':9s} {'runs':>5s} {'declined':>8s} | used >= 95% {'70-95%':>7s} {'under 70%':>9s} | cart of those under 70%: {'empty or unread':>15s} {'short':>6s} {'whole':>6s} | of the others: {'empty or unread':>15s} {'short':>6s} {'whole':>6s}")
for name, pick in groups[:3]:
    rs = [r for r in runs if pick(r['agent']) and size[r['task']] >= 3]
    d = [r for r in rs if r['term'] == 'declined']
    sh = [(r['steps'] / limit[r['task']], (r['cart'] or 0), size[r['task']]) for r in d]
    def carts(xs):
        return sum(c == 0 for _, c, n in xs), sum(0 < c < n for _, c, n in xs), sum(c >= n for _, c, n in xs)
    e, o = carts([x for x in sh if x[0] < EARLY]), carts([x for x in sh if x[0] >= EARLY])
    print(f"   {name:9s} {len(rs):5d} {len(d):8d} | {sum(x[0] >= .95 for x in sh):11d} {sum(EARLY <= x[0] < .95 for x in sh):7d} {sum(x[0] < EARLY for x in sh):9d} |"
          f"                          {e[0]:15d} {e[1]:6d} {e[2]:6d} |                {o[0]:15d} {o[1]:6d} {o[2]:6d}")

early_by = collections.Counter(r['agent'] for r in runs if size[r['task']] >= 3 and r['term'] == 'declined' and r['steps'] < EARLY * limit[r['task']])
stopped_by = collections.Counter((r['agent'], str(r['end'])) for r in runs if r['end'] != 'finished')
per_agent = sum(1 for r in runs if r['agent'] == agents[0] and size[r['task']] >= 3)
print(f'   every agent, declines with under {EARLY:.0%} of the limit used on these tasks (of {per_agent} runs each): ' + ', '.join(f'{a} {early_by[a]}' for a in sorted(agents, key=lambda a: early_by[a])))
print('   runs the validator ended (all tasks): ' + (', '.join(f'{a} {why} {n}' for (a, why), n in sorted(stopped_by.items())) or 'none'))

code = lambda r: ('P' if r['passed'] else 'D' if r['term'] == 'declined' else 'O' if r['term'] == 'placed_order' else 'X') + str(r['steps'])
print(f'\n4. tasks of three items or more on which train declined with under {EARLY:.0%} of the step limit used')
tot = collections.Counter()
for t in sorted(BIG, key=lambda t: (size[t], limit[t])):
    tr = [r for r in by_task[t] if r['agent'] == 'train']
    early = [r for r in tr if r['term'] == 'declined' and r['steps'] < EARLY * limit[t]]
    key = 'early' if early else 'rest'
    for a in ('train', 'sasu_v8', 'XING'):
        tot[key, a, 'passed'] += sum(r['passed'] for r in by_task[t] if r['agent'] == a)
        tot[key, a, 'runs'] += sum(1 for r in by_task[t] if r['agent'] == a)
    tot[key, 'all', 'passed'] += sum(r['passed'] for r in by_task[t])
    tot[key, 'all', 'runs'] += len(by_task[t])
    tot[key, 'tasks'] += 1
    tot[key, 'nobody'] += not any(r['passed'] for r in by_task[t])
    if early:
        row = ' | '.join(f"{a} {' '.join(code(r) for r in by_task[t] if r['agent'] == a):11s}" for a in ('train', 'sasu_v8', 'XING'))
        print(f"   {t} {world[t]} {size[t]} items, limit {limit[t]:3d} | {row} | all agents passed {sum(r['passed'] for r in by_task[t]):2d} of {len(by_task[t])}")
for key, label in (('early', 'these tasks'), ('rest', 'the other tasks of three items or more')):
    print(f"   {label}: {tot[key, 'tasks']} tasks ({tot[key, 'nobody']} that no agent passed); passed: "
          + ', '.join(f"{a} {tot[key, a, 'passed']} of {tot[key, a, 'runs']}" for a in ('train', 'sasu_v8', 'XING', 'all')))

if fit:
    print('\n5. the plan as a heavy call: tasks where it fits under each ceiling (cost so far + guess + STEP_ROOM x steps left <= ceiling)')
    print(f'   taken: ${BEFORE} spent before the plan, {used_each:g} steps used an item before it, a task\'s largest step count as its limit; guesses by size {fit}')
    print(f"   {'items':>5s} {'tasks':>6s} " + ' '.join(f'{"fits at $%.4f" % c:>16s} {"up to steps":>12s}' for c in CEILINGS))
    total = collections.Counter()
    for n in sizes:
        ts = [t for t in size if size[t] == n]
        if n not in fit:
            print(f'   {n:5d} {len(ts):6d}   no local guess')
            continue
        out = f'   {n:5d} {len(ts):6d} '
        for c in CEILINGS:
            most = (c - BEFORE - fit[n]) / STEP_ROOM + used_each * n            # the largest step limit under which the plan fits
            ok = sum(limit[t] <= most for t in ts)
            total[c] += ok
            out += f' {ok:8d} of {len(ts):2d}   {max(0, int(most)):12d}'
        print(out)
    print(f"   {'all':>5s} {len(size):6d} " + ' '.join(f' {total[c]:8d} of {len(size):2d} ({total[c] / len(size):3.0%})    ' for c in CEILINGS))
