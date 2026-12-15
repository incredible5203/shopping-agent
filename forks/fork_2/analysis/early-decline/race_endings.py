"""Early declines of fork_2 (`train`) on tasks of three items and more: what the race bodies show.

For the early-decline root-cause analysis (early-decline-root-cause-2026-12-15.md). Reads the v21 replay work folders
(eps<RACE>.pkl, and roles<RACE>.json from replay/roles_v21.py), so carts are read as the v21 instruments read them.
Size, step limit and "early" are those of Wesley's race_readout.py (v20 review), which this reproduces for D2:
  size   the most common cart size among the runs that passed by ordering; else among the runs that ordered
  limit  the largest step count any harvested run reached on the task
  early  a run that ended with under 70% of that limit

Parts, per race:
  1  endings on tasks of three items and more: early endings split into declines and orders, all declines, passes,
     and the median share of the limit at which declines and orders came (train, sasu_v8, the rest of the field)
  2  every agent's share of early declines on these tasks, with its passes (the field ranking)
  3  twin runs (each task is run on two validators): tasks where both of an agent's runs declined early and the step
     gap between the two; early declines by validator
  4  the prefix train shares with sasu_v8 on the same task (steps equal in role and arguments, questions to the
     shopper left out because their wording varies), and the steps each agent takes after it, by train's ending
  5  raw observation volume (JSON characters per step) by world, with train's and sasu_v8's early-decline shares
  6  what the early declines cost: on the tasks where train declined early, the passes of the rest of the field and of
     sasu_v8, and train's own

usage: python3 -I -B race_endings.py REPO_ROOT WORK_ROOT RACE [RACE ...]
       WORK_ROOT holds v21-replay<RACE>/ (for example /work/_tensor/oro/local-runs/anthony-2026-12-15)
"""
import collections
import json
import os
import pickle
import statistics
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
races = sys.argv[3:]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

EARLY = 0.70
WATCH = ('train', 'sasu_v8')


def med(xs, digits=2):
    return round(statistics.median(xs), digits) if xs else '-'


def step_key(c):
    return (c['role'], json.dumps(c['args'] or {}, sort_keys=True))


def common(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def read(race):
    E.DERIVED.clear()
    E.DERIVED_MODE.clear()
    folder = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(folder, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(folder, f'roles{race}.json'))
    runs = []
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        refusals = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        at = k if k is not None else refusals[-1] if refusals else len(calls)
        runs.append(dict(agent=e['agent'], val=str(e.get('val'))[:6], task=b['task_id'], world=str(b.get('family'))[:8],
                         passed=bool(b.get('passed')), term=str(b.get('termination_code')), steps=b.get('step_count') or 0,
                         cart=len(E.cart_at(calls, at)), keys=[step_key(c) for c in calls if c['role'] != 'ask'],
                         vol=sum(len(json.dumps(c['obs'], default=str)) for c in calls)))
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    size, limit = {}, {}
    for t, rs in by_task.items():
        won = collections.Counter(r['cart'] for r in rs if r['passed'] and r['term'] == 'placed_order' and r['cart'])
        placed = collections.Counter(r['cart'] for r in rs if r['term'] == 'placed_order' and r['cart'])
        size[t] = (won or placed or collections.Counter({0: 1})).most_common(1)[0][0]
        limit[t] = max(r['steps'] for r in rs)
    for r in runs:
        r['share'] = r['steps'] / limit[r['task']] if limit[r['task']] else 1.0
        r['early'] = r['share'] < EARLY
        r['early_decline'] = r['early'] and r['term'] == 'declined'
    big = {t for t in by_task if size[t] >= 3}
    return runs, by_task, big


def part1(runs, big):
    print('1. endings on tasks of three items and more (early: under 70% of the step limit)')
    groups = [(a, [r for r in runs if r['agent'] == a and r['task'] in big]) for a in WATCH]
    groups.append(('the field', [r for r in runs if r['agent'] not in WATCH and r['task'] in big]))
    for name, mine in groups:
        if not mine:
            continue
        n = len(mine)
        ed = sum(r['early_decline'] for r in mine)
        eo = [r for r in mine if r['early'] and r['term'] == 'placed_order']
        d = [r for r in mine if r['term'] == 'declined']
        o = [r for r in mine if r['term'] == 'placed_order']
        print(f'   {name:9s} runs {n:4d}; early declines {ed:3d} ({ed / n:.0%}); early orders {len(eo):3d} ({len(eo) / n:.0%}, passed {sum(r["passed"] for r in eo)}); '
              f'all declines {len(d)} ({len(d) / n:.0%}); passed {sum(r["passed"] for r in mine)}; median share of the limit: declines {med([r["share"] for r in d])}, orders {med([r["share"] for r in o])}')


def part2(runs, big):
    rate = {}
    for a in sorted({r['agent'] for r in runs}):
        mine = [r for r in runs if r['agent'] == a and r['task'] in big]
        if mine:
            rate[a] = (sum(r['early_decline'] for r in mine), len(mine), sum(r['passed'] for r in mine))
    order = sorted(rate.items(), key=lambda kv: (-kv[1][0] / kv[1][1], kv[0]))
    print('2. early declines on these tasks, every agent (runs; passes): ' + ', '.join(f'{a} {n}/{m} ({n / m:.0%}; {p})' for a, (n, m, p) in order))


def part3(runs, big):
    print('3. twin runs and validators')
    for a in WATCH:
        twins = collections.defaultdict(list)
        for r in runs:
            if r['agent'] == a and r['task'] in big:
                twins[r['task']].append(r)
        both, one, gaps = 0, 0, []
        for rs in twins.values():
            e = [r for r in rs if r['early_decline']]
            if len(rs) == 2 and len(e) == 2:
                both += 1
                gaps.append(abs(rs[0]['steps'] - rs[1]['steps']))
            elif e:
                one += 1
        vals = collections.defaultdict(lambda: [0, 0])
        for r in runs:
            if r['agent'] == a and r['task'] in big:
                vals[r['val']][0] += r['early_decline']
                vals[r['val']][1] += 1
        print(f'   {a}: tasks where both runs declined early {both} (step gaps {sorted(gaps)}, median {med(gaps, 1)}); tasks where one did {one}; '
              f'by validator: ' + ', '.join(f'{v} {x[0]}/{x[1]}' for v, x in sorted(vals.items())))


def part4(runs, by_task, big):
    print("4. the prefix train shares with sasu_v8 on the same task, and the steps after it (questions left out)")
    stats = collections.defaultdict(list)
    for r in runs:
        if r['agent'] != 'train' or r['task'] not in big:
            continue
        source = [s for s in by_task[r['task']] if s['agent'] == 'sasu_v8']
        if not source:
            continue
        best = max(source, key=lambda s: common(r['keys'], s['keys']))
        p = common(r['keys'], best['keys'])
        group = 'early decline' if r['early_decline'] else 'other decline' if r['term'] == 'declined' else 'order'
        stats[group].append((p, len(r['keys']) - p, len(best['keys']) - p))
    for g in ('early decline', 'other decline', 'order'):
        xs = stats.get(g) or []
        if xs:
            print(f'   train {g:13s} runs {len(xs):3d}: shared prefix median {med([x[0] for x in xs], 1)}; after it: train median {med([x[1] for x in xs], 1)}, '
                  f'sasu_v8 median {med([x[2] for x in xs], 1)}; train ended within 10 steps of the prefix in {sum(x[1] <= 10 for x in xs)}')


def part5(runs, big):
    print('5. raw observation volume per world (JSON characters per step, median over the runs on these tasks)')
    for w in sorted({r['world'] for r in runs}):
        line = []
        for a in WATCH:
            mine = [r for r in runs if r['agent'] == a and r['task'] in big and r['world'] == w]
            if mine:
                e = sum(r['early_decline'] for r in mine)
                line.append(f'{a}: runs {len(mine)}, early declines {e} ({e / len(mine):.0%}), {med([r["vol"] / max(1, r["steps"]) for r in mine], 0):,.0f} characters per step')
        if line:
            print(f'   {w}: ' + '; '.join(line))


def part6(runs, by_task, big):
    mine = [r for r in runs if r['agent'] == 'train' and r['task'] in big and r['early_decline']]
    tasks = sorted({r['task'] for r in mine})
    field = [r for t in tasks for r in by_task[t] if r['agent'] != 'train']
    source = [r for t in tasks for r in by_task[t] if r['agent'] == 'sasu_v8']
    own = [r for t in tasks for r in by_task[t] if r['agent'] == 'train']
    some = sum(any(r['passed'] for r in by_task[t]) for t in tasks)
    print(f'6. on the {len(tasks)} tasks where train declined early ({len(mine)} runs; {some} tasks some agent passed): the rest of the field passed '
          f'{sum(r["passed"] for r in field)} of {len(field)} runs ({sum(r["passed"] for r in field) / max(1, len(field)):.1%}); sasu_v8 '
          f'{sum(r["passed"] for r in source)} of {len(source)}; train {sum(r["passed"] for r in own)} of {len(own)}')
    return len(mine), sum(r['passed'] for r in field), len(field), sum(r['passed'] for r in source), len(source)


total = collections.Counter()
for race in races:
    runs, by_task, big = read(race)
    print(f'== race {race}: {len(runs)} runs, {len(by_task)} tasks, {len(big)} of three items and more')
    part1(runs, big)
    part2(runs, big)
    part3(runs, big)
    part4(runs, by_task, big)
    part5(runs, big)
    n, fp, f, sp, s = part6(runs, by_task, big)
    total.update({'early': n, 'field_passed': fp, 'field': f, 'source_passed': sp, 'source': s})
print(f"all races: train's early declines {total['early']}; on their tasks the rest of the field passed {total['field_passed']} of {total['field']} runs "
      f"({total['field_passed'] / max(1, total['field']):.1%}), sasu_v8 {total['source_passed']} of {total['source']} ({total['source_passed'] / max(1, total['source']):.1%})")
