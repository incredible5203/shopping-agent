"""Declines after hearing, part 5: runs that declined at the step after their last question, with no search between.

In race 51 several of `train`'s declines after hearing came at the very next step after its questions. For every agent
in races 50-54 (the builder's v21 replay folders; read only): runs that declined with nothing but questions and the
decline after their last question, by validator and agent; and for `train`'s, the other runs of the same task (the
other validator's `train` run and the source's two runs) and how they ended.

usage: python3 -I -B d5_after_questions.py REPO_ROOT WORK_ROOT RACE [RACE ...]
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
    count = collections.Counter()
    agents = collections.defaultdict(collections.Counter)
    runs = collections.defaultdict(list)
    limit = collections.defaultdict(int)
    for e in eps:
        if e['body']:
            limit[e['body']['task_id']] = max(limit[e['body']['task_id']], e['body'].get('step_count') or 0)
    early = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        if e['agent'] in ('train', 'sasu_v8'):
            early[(e['agent'], e['val'][:6], 'runs')] += 1
            early[(e['agent'], e['val'][:6], 'early')] += (b.get('termination_code') == 'declined'
                                                         and (b.get('step_count') or 0) < 0.7 * limit[b['task_id']])
        calls = E.calls_of(b)
        asks = [k for k, x in enumerate(calls) if x['role'] == 'ask']
        right_after = (b.get('termination_code') == 'declined' and bool(asks)
                       and all(x['role'] in ('ask', 'refuse') for x in calls[asks[-1]:]))
        v = e['val'][:6]
        count[(v, 'runs')] += 1
        count[(v, 'right after')] += right_after
        if right_after:
            agents[v][e['agent']] += 1
        if e['agent'] in ('train', 'sasu_v8'):
            runs[(e['agent'], b['task_id'])].append({'val': v, 'steps': b.get('step_count'), 'end': b.get('termination_code'),
                                                     'cat': b.get('failure_category'), 'passed': bool(b.get('passed')),
                                                     'right_after': right_after})
    print(f'race {race}: declines before 70% of the task\'s step limit (all tasks), by validator: '
          + '; '.join(f'{a} {v}: {early[(a, v, "early")]} of {early[(a, v, "runs")]}' for a, v in sorted({(k[0], k[1]) for k in early})))
    print(f'race {race}: runs that declined at the step after their last question, by validator')
    for v in sorted({k[0] for k in count}):
        print(f'   {v}: {count[(v, "right after")]} of {count[(v, "runs")]} runs; by agent ' + (', '.join(f'{a} {n}' for a, n in agents[v].most_common()) or '-'))
    show = lambda r: f'{r["val"]} {r["steps"]} steps, {r["end"]}' + (', passed' if r['passed'] else f', {r["cat"]}')
    for (agent, task), rs in sorted(runs.items()):
        if agent != 'train' or not any(r['right_after'] for r in rs):
            continue
        print(f'   train {task}: ' + '; '.join(show(r) + (' (right after)' if r['right_after'] else '') for r in rs)
              + ' | source: ' + '; '.join(show(r) for r in runs.get(('sasu_v8', task), [])))
    # train's early declines (all tasks): did the run hear a requirement, did any run of the race pass the task by
    # ordering, and did train's other run or a source run pass it
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passable = {e['body']['task_id'] for e in eps if e['body'] and e['body'].get('passed') and e['body'].get('termination_code') == 'placed_order'}
    summary = collections.Counter()
    listed = []
    for e in eps:
        b = e['body']
        if not b or e['agent'] != 'train' or b.get('termination_code') != 'declined' or (b.get('step_count') or 0) >= 0.7 * limit[b['task_id']]:
            continue
        t = b['task_id']
        heard = False
        for x in E.calls_of(b):
            if x['role'] == 'ask':
                obs = E.unwrap(x['obs'])
                reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
                p = parsed.get((t, reply)) if isinstance(reply, str) else None
                heard = heard or bool(p and not p.get('ref'))
        v = e['val'][:6]
        others = [r for r in runs[('train', t)] if r['val'] != v] + runs.get(('sasu_v8', t), [])
        summary[(v, 'early')] += 1
        summary[(v, 'heard')] += heard
        summary[(v, 'passable')] += t in passable
        summary[(v, 'heard, passable')] += heard and t in passable
        summary[(v, 'another run of train or the source passed')] += any(r['passed'] for r in others)
        listed.append(f'      {v} {t} {b.get("step_count")}/{limit[t]} steps; heard {"yes" if heard else "no"}; '
                      f'passing order in the race {"yes" if t in passable else "no"}; others: ' + '; '.join(show(r) for r in others))
    print(f'   train\'s early declines (all tasks), by validator: ' + '; '.join(
        f'{v}: ' + ', '.join(f'{k} {summary[(v, k)]}' for k in ('early', 'heard', 'passable', 'heard, passable', 'another run of train or the source passed'))
        for v in sorted({k[0] for k in summary})))
    if race == 51:
        print('\n'.join(sorted(listed)))
    del eps
