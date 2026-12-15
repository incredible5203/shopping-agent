"""The registered race readout (D1 to D5 of the v18 review) with carts read by replay_roles.py.

For the v20 review. My script of December 13 (notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/race_by_size.py)
sizes a task by the number of lines in the carts of the runs that passed it, and reads a cart with fork_2's
role-free reader. In race 54's world w-08976aa5bd58 that reader takes a page of search results for a cart (a search
row holds one id and one number named `amount`, its price), so the sizes of that world's 30 tasks came out wrong,
and with them the set "tasks of three items and more" that D2 to D5 are read on. This script reads the same
measures from a replay folder's eps<RACE>.pkl with the roles and carts of replay_roles.py (validated there against
every recorded cart view). D1 needs no cart and is the same in both scripts.

  size of a task   the most common number of cart lines among the runs that passed it by ordering; for a task
                   nobody passed, among the runs that placed an order
  step limit       the largest step count any harvested run reached on the task
  D1               runs the validator ended (end_reason other than finished), by agent and kind
  D2               declines with under 70% of the step limit used on tasks of three items and more
  D3               the cart those runs held when they declined: empty, short of the task's size, whole
  D4               passes on tasks of three items and more
  D5               median steps of the runs that declined on such tasks, by size

usage: python3 -I -B race_readout.py REPO_ROOT RACE=WORK_DIR [RACE=WORK_DIR ...] [--agents NAME,NAME,...]
"""
import collections
import os
import pickle
import statistics
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import replay_roles  # noqa: E402

replay_roles.apply(E)
args = sys.argv[2:]
watch = args.pop(args.index('--agents') + 1).split(',') if '--agents' in args else ['train', 'sasu_v8', 'XING']
args = [a for a in args if a != '--agents']
EARLY = 0.70

for spec in args:
    race, work = spec.split('=', 1)
    E.DERIVED.clear()
    E.DERIVED_MODE.clear()
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    runs = []
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        refusals = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        at = k if k is not None else refusals[-1] if refusals else len(calls)
        runs.append(dict(agent=e['agent'], task=b['task_id'], world=str(b.get('family'))[:8], passed=bool(b.get('passed')), term=str(b.get('termination_code')),
                         steps=b.get('step_count') or 0, cart=len(E.cart_at(calls, at)), end=b.get('end_reason')))
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    size, limit, how = {}, {}, {}
    for t, rs in by_task.items():
        won = collections.Counter(r['cart'] for r in rs if r['passed'] and r['term'] == 'placed_order' and r['cart'])
        placed = collections.Counter(r['cart'] for r in rs if r['term'] == 'placed_order' and r['cart'])
        size[t] = (won or placed or collections.Counter({0: 1})).most_common(1)[0][0]
        how[t] = 'passers' if won else 'orders' if placed else 'none'
        limit[t] = max(r['steps'] for r in rs)
    agents = sorted({r['agent'] for r in runs})
    print(f'race {race}: {len(runs)} runs of {len(agents)} agents on {len(by_task)} tasks')
    print('0. tasks by size and world (sized from the passers; from orders alone; not sized)')
    for w in sorted({r['world'] for r in runs}):
        ts = [t for t in by_task if by_task[t][0]['world'] == w]
        c = collections.Counter(size[t] for t in ts)
        print(f'   {w}: ' + '  '.join(f'{n} items: {c[n]}' for n in sorted(c)) + f'   ({sum(how[t] == "passers" for t in ts)}; {sum(how[t] == "orders" for t in ts)}; {sum(how[t] == "none" for t in ts)})')
    big = {t for t in by_task if size[t] >= 3}
    print(f'D1. runs the validator ended: ' + ('; '.join(f'{a} {kind} {n}' for (a, kind), n in sorted(collections.Counter((r['agent'], r['end']) for r in runs if r['end'] and r['end'] != 'finished').items())) or 'none'))
    print(f'D2 to D5 on the {len(big)} tasks of three items and more')
    early_all = {}
    for a in agents:
        mine = [r for r in runs if r['agent'] == a and r['task'] in big]
        d = [r for r in mine if r['term'] == 'declined']
        early = [r for r in d if r['steps'] < EARLY * limit[r['task']]]
        early_all[a] = (len(early), len(mine))
        if a not in watch:
            continue
        kinds = collections.Counter('empty' if not r['cart'] else 'whole' if r['cart'] >= size[r['task']] else 'short' for r in early)
        med = {n: int(statistics.median([r['steps'] for r in d if size[r['task']] == n])) for n in sorted({size[r['task']] for r in d})}
        print(f'   {a}: runs {len(mine)}; passed {sum(r["passed"] for r in mine)} (D4); declined {len(d)}; D2 declined with under 70% of the limit {len(early)} ({len(early) / max(1, len(mine)):.0%}); '
              f'D3 their carts: empty {kinds["empty"]}, short {kinds["short"]}, whole {kinds["whole"]}; D5 median steps of declines by size {med}')
    print('   every agent, D2 (early declines of runs on these tasks): ' + ', '.join(f'{a} {n}/{m}' for a, (n, m) in sorted(early_all.items(), key=lambda kv: kv[1][0])))
    if 'train' in agents:
        stopped = sorted({r['task'] for r in runs if r['agent'] == 'train' and r['task'] in big and r['term'] == 'declined' and r['steps'] < EARLY * limit[r['task']]})
        others = sorted(big - set(stopped))
        for name, ts in (('tasks where train declined early', stopped), ('the other tasks of three items and more', others)):
            rs = [r for t in ts for r in by_task[t]]
            line = '; '.join(f'{a} {sum(r["passed"] for r in rs if r["agent"] == a)} of {sum(r["agent"] == a for r in rs)}' for a in watch if a in agents)
            print(f'   {name}: {len(ts)} tasks ({sum(not any(r["passed"] for r in by_task[t]) for t in ts)} that no agent passed); passed: {line}; all {sum(r["passed"] for r in rs)} of {len(rs)}')
    by = collections.Counter()
    for r in runs:
        if r['agent'] in watch:
            by[(r['agent'], 'runs')] += 1
            by[(r['agent'], 'passed')] += r['passed']
    print('   all tasks: ' + '; '.join(f'{a} {by[(a, "passed")]} of {by[(a, "runs")]}' for a in watch if a in agents))
