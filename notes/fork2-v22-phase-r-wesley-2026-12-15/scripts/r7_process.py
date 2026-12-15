"""R7, part 1: what `train`'s process misses were, read from what the passing runs on the same tasks did and it did not.

Phase R of the fork_2 v22 plan (R7: where `train` loses its passes), run first on the user's approval. The race bodies
carry no request text and no detail of a process miss (`observable_issues` is empty), so the missed step is inferred
from actions. For every task of a race on which some run passed (any agent), and on which `train` ordered and failed
with `process_requirement_missed`, this compares `train`'s failed run with the task's passing runs:
  - messages sent to the shopper (calls with the role `ask`), in all;
  - a message after the last cart edit and before the accepted checkout (a pre-checkout message: an approval, the
    total, a summary);
  - a cart view in the same window.
Each of `train`'s misses is then put in one class, in this order:
  - no pre-checkout message, where most passing runs (60% or more) sent one;
  - more messages than any passing run sent;
  - fewer messages than every passing run sent;
  - not told apart by messages.
It also prints, per race, sample pre-checkout messages of passing runs (what they told or asked), and the same of
`train`'s failed runs where it sent one. Read only: the builder's v21 replay folders (eps<RACE>.pkl, roles<RACE>.json).

usage: python3 -I -B r7_process.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import os
import pickle
import statistics
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402


def features(b):
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    asks = [i for i, c in enumerate(calls) if c['role'] == 'ask']
    if k is None:
        return None
    edits = [i for i, c in enumerate(calls[:k]) if c['role'] == 'cart']
    last_edit = edits[-1] if edits else -1
    pre = [i for i in asks if last_edit < i < k]
    texts = [' '.join(str(v) for v in (calls[i]['args'] or {}).values() if isinstance(v, str))[:160] for i in pre]
    viewed = any(c['role'] == 'cart_view' for c in calls[last_edit + 1:k])
    return dict(messages=len(asks), pre=len(pre), pre_texts=texts, viewed=viewed)


grand = collections.Counter()
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    by_task = collections.defaultdict(list)
    for e in eps:
        if e['body']:
            by_task[e['body']['task_id']].append(e)
    del eps
    c = collections.Counter()
    samples_pass, samples_train = collections.Counter(), collections.Counter()
    for t, runs in by_task.items():
        passing = [features(e['body']) for e in runs if e['body'].get('passed') and e['body'].get('termination_code') == 'placed_order']
        passing = [f for f in passing if f]
        if not passing:
            continue
        misses = [e for e in runs if e['agent'] == 'train' and not e['body'].get('passed')
                  and e['body'].get('failure_category') == 'process_requirement_missed' and e['body'].get('termination_code') == 'placed_order']
        if misses:   # the task's passing runs, counted once however many of train's runs missed on it
            c['tasks'] += 1
            c['passing runs on those tasks'] += len(passing)
            c['passing runs with a pre-checkout message'] += sum(1 for p in passing if p['pre'])
        for e in misses:
            f = features(e['body'])
            if not f:
                c['train misses, no accepted checkout found'] += 1
                continue
            share_pre = sum(1 for p in passing if p['pre']) / len(passing)
            most = max(p['messages'] for p in passing)
            least = min(p['messages'] for p in passing)
            if share_pre >= 0.6 and not f['pre']:
                kind = 'no pre-checkout message, where most passing runs sent one'
            elif f['messages'] > most:
                kind = 'more messages than any passing run'
            elif f['messages'] < least:
                kind = 'fewer messages than every passing run'
            else:
                kind = 'not told apart by messages'
            c[kind] += 1
            c['train misses'] += 1
            c['train misses with a pre-checkout message'] += bool(f['pre'])
            c['train messages, summed'] += f['messages']
            c['passing messages, median per task, summed'] += statistics.median(p['messages'] for p in passing)
            for p in passing:
                for text in p['pre_texts'][:1]:
                    samples_pass[text[:120]] += 1
            for text in f['pre_texts'][:1]:
                samples_train[text[:120]] += 1
    for k, v in c.items():
        grand[k] += v
    n = c['train misses']
    print(f'race {race}: train\'s process misses on orders, on tasks some run passed: {n} (on {c["tasks"]} tasks)')
    if n:
        print(f'   passing runs on those tasks: {c["passing runs on those tasks"]}, of them with a pre-checkout message '
              f'{c["passing runs with a pre-checkout message"]} ({c["passing runs with a pre-checkout message"] / c["passing runs on those tasks"]:.0%}); '
              f'train\'s misses with one: {c["train misses with a pre-checkout message"]} ({c["train misses with a pre-checkout message"] / n:.0%})')
        print(f'   messages: train {c["train messages, summed"] / n:.1f} a run; passing runs, median per task, {c["passing messages, median per task, summed"] / n:.1f}')
        for kind in ('no pre-checkout message, where most passing runs sent one', 'more messages than any passing run',
                     'fewer messages than every passing run', 'not told apart by messages', 'train misses, no accepted checkout found'):
            if c[kind]:
                print(f'   {c[kind]:4d}  {kind}')
        print('   the passing runs\' pre-checkout messages, most frequent:')
        for text, m in samples_pass.most_common(6):
            print(f'      {m:3d}  {text}')
        if samples_train:
            print('   train\'s pre-checkout messages on these misses, most frequent:')
            for text, m in samples_train.most_common(4):
                print(f'      {m:3d}  {text}')
n = grand['train misses']
print(f'\nraces together: train\'s process misses on orders, on tasks some run passed: {n} (on {grand["tasks"]} tasks)')
for kind in ('no pre-checkout message, where most passing runs sent one', 'more messages than any passing run',
             'fewer messages than every passing run', 'not told apart by messages', 'train misses, no accepted checkout found'):
    if grand[kind]:
        print(f'   {grand[kind]:4d}  {kind}')
if n:
    print(f'   passing runs with a pre-checkout message {grand["passing runs with a pre-checkout message"]} of {grand["passing runs on those tasks"]}; '
          f'train\'s misses with one {grand["train misses with a pre-checkout message"]} of {n}')
