"""Audit the scope of v22 R7 with the builder's local episode data.

From private/oro run python3 -I -B notes/review-fork2-v22-plan-codex-2026-12-15/scripts/declines-Codex.py
No agents run. Size and step limit follow the early-decline study's proxies.
A peer success on the same task is evidence of feasibility, never a causal estimate.
"""
from collections import Counter, defaultdict
from importlib import reload
import json
from pathlib import Path
import pickle
import sys

base = Path('forks/fork_2/analysis')
work = Path('../../local-runs/anthony-2026-12-15')
sys.path[:0] = [str(base/'e2-judge/replay'), str(base/'v21-instruments/replay')]
import engine51 as E
import roles_v21 as R


class Data(pickle.Unpickler):
    def find_class(self, module, name):
        raise ValueError((module, name))


def read(race):
    reload(E)
    path = work / f'v21-replay{race}'
    R.load(E, path / f'roles{race}.json')
    tasks, refusals = defaultdict(list), Counter()
    with (path / f'eps{race}.pkl').open('rb') as f:
        episodes = Data(f).load()
    for episode in episodes:
        b = episode['body']
        if not b:
            continue
        calls = E.calls_of(b)
        for c in calls:
            if c['role'] != 'buy' or R.classify(E, c['obs']) != 'refused':
                continue
            refusal = E.unwrap(c['obs']).get('refusal')
            refusals['calls'] += 1
            refusals['multiple messages'] += int(isinstance(refusal, list) and len(refusal) > 1)
            refusals['train calls'] += int(episode['agent'] == 'train')
        k = E.final_buy(calls)
        if k is None:
            k = next((i for i in reversed(range(len(calls))) if calls[i]['role'] == 'refuse'), len(calls))
        tasks[b['task_id']].append(dict(agent=episode['agent'], val=episode['val'], passed=b['passed'],
                                       steps=b['step_count'], size=len(E.cart_at(calls, k)),
                                       end=b['termination_code'], cause=b['failure_category']))
    assert len(tasks) == 90
    print('race', race, 'checkout refusals', dict(sorted(refusals.items())), flush=True)
    return tasks


def summary(tasks, cut):
    counts, early, losses, solvable = Counter(), Counter(), Counter(), Counter()
    for task, runs in tasks.items():
        limit = max(r['steps'] for r in runs)
        sizes = Counter(r['size'] for r in runs if r['end'] == 'placed_order' and r['size'] and r['passed'])
        if not sizes:
            counts['size from fallback'] += 1
            sizes = Counter(r['size'] for r in runs if r['end'] == 'placed_order' and r['size'])
        size = sizes.most_common(1)[0][0] if sizes else 0
        counts['unknown size'] += int(not size)
        mine = [r for r in runs if r['agent'] == 'train']
        source = [r for r in runs if r['agent'] == 'sasu_v8']
        peers = [r for r in runs if r['agent'] not in ('train', 'sasu_v8')]
        assert len(mine) == len(source) == 2
        feasible = any(s['passed'] for s in source + peers)
        for r in mine:
            counts['train'] += 1
            counts['pass'] += r['passed']
            if not r['passed']:
                losses[r['cause']] += 1
                if feasible:
                    solvable[r['cause']] += 1
        if size < 3:
            continue
        def is_early(r):
            return r['end'] == 'declined' and 100 * r['steps'] < cut * limit
        selected = [r for r in mine if is_early(r)]
        counts['big'] += len(mine)
        counts['source early'] += sum(map(is_early, source))
        counts['early'] += len(selected)
        if not selected:
            continue
        counts['tasks'] += 1
        counts['peer passed tasks'] += feasible
        counts['peer passed slots'] += len(selected) * feasible
        counts['peer order passed slots'] += len(selected) * any(
            s['passed'] and s['end'] == 'placed_order' for s in source + peers)
        for r in selected:
            early[r['cause'] if not r['passed'] else 'passed'] += 1
            matches = [s for s in source if s['val'] == r['val']]
            assert len(matches) <= 1
            counts['same validator source runs'] += len(matches)
            counts['same validator source passes'] += sum(s['passed'] for s in matches)
        for scope, rows in [('train', mine), ('source', source), ('others', peers)]:
            counts[scope + ' affected runs'] += len(rows)
            counts[scope + ' affected passes'] += sum(r['passed'] for r in rows)
    return counts, early, losses, solvable


aggregate = defaultdict(Counter)
read(49)  # I17 includes race 49 in the development split. R7 starts at race 50.
print('Each race has 90 tasks. A slot is one train run. Peer feasibility includes the source.')
for race, version in zip(range(50, 55), [0, 8, 13, 17, 18]):
    tasks = read(race)
    for cut in (60, 70, 80):
        counts, early, losses, solvable = summary(tasks, cut)
        aggregate[cut].update(counts)
        if cut == 70:
            print('race', race, 'v' + str(version), dict(sorted(counts.items())))
            print('  early decline by recorded verdict', dict(sorted(early.items())))
            print('  all losses', dict(sorted(losses.items())))
            print('  losses on tasks a peer passed', dict(sorted(solvable.items())), flush=True)
            aggregate['early'].update(early)
            aggregate['losses'].update(losses)
            aggregate['solvable'].update(solvable)
for label in [60, 70, 80, 'early', 'losses', 'solvable']:
    print('pooled', label, dict(sorted(aggregate[label].items())))
a = aggregate[70]
assert (a['big'], a['early'], a['source early'], a['tasks']) == (454, 87, 14, 62)
assert (a['source affected passes'], a['source affected runs']) == (5, 124)
assert a['others affected runs'] + a['source affected runs'] == 2498
assert a['others affected passes'] + a['source affected passes'] == 86

# Test if the inherited F' measurement covers the per-kind estimator in M.
types, repeated, cache = Counter(), Counter(), Counter()
for log in sorted((work / 'v21-events-g').glob('KE6-v21-s?/events/*.json')):
    trace = json.loads(log.read_text())
    calls = next(e['model'] for e in reversed(trace) if e['kind'] == 'calls')
    seen = set()
    for row in calls:
        kind = row['call']
        key = row['model'], kind
        types[kind] += 1
        if key in seen:
            repeated[kind] += 1
        if row.get('cached'):
            cache[kind] += 1
        seen.add(key)
print('v21 G recorded calls', sum(types.values()), dict(sorted(types.items())))
print('  repeats by model and kind within episode', dict(sorted(repeated.items())))
print('  calls with cached tokens', dict(sorted(cache.items())))
assert sum(types.values()) == 385
