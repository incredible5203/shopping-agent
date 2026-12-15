"""R7, part 6: when `train` declined or ordered wrong on a task others passed, had it seen the line the passing orders held?

Phase R of the fork_2 v22 plan. For every task of races 50-54 with a passing order (any agent), the accepted lines are
the lines of its passing orders. For each failed run of `train` there (declined with `request_not_met`, or ordered and
judged `request_not_met` or `not_the_best_option`), and the same for the source and the best five as controls:
  - **opened:** an accepted line was the subject of an open or offer call (its own page read);
  - **shown:** an accepted line appeared in a search, browse, compare or cart-view reply, but was never opened;
  - **never seen:** no accepted line appeared anywhere in the run's replies.
Also whether the run heard a held-back requirement (the pipeline's reveal parse), since a run that heard one may have
rightly turned away a line that does not meet it. Read only: the builder's v21 replay folders.

usage: python3 -I -B r7_seen.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

grand = collections.Counter()
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    accepted = collections.defaultdict(set)
    for e in eps:
        b = e['body']
        if b and b.get('passed') and b.get('termination_code') == 'placed_order':
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                accepted[b['task_id']] |= set(E.cart_at(calls, k))
    c = collections.Counter()
    for e in eps:
        b = e['body']
        if not b or b.get('passed') or b['task_id'] not in accepted:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        cat, term = b.get('failure_category'), b.get('termination_code')
        if term == 'declined' and cat == 'request_not_met':
            kind = 'declined'
        elif term == 'placed_order' and cat in ('request_not_met', 'not_the_best_option'):
            kind = 'wrong order'
        else:
            continue
        lines = accepted[b['task_id']]
        opened = shown = heard = False
        for x in E.calls_of(b):
            text = json.dumps(x['obs'], ensure_ascii=False) if x['obs'] is not None else ''
            if x['role'] in ('open', 'offer') and any(line in json.dumps(x['args']) or line in text[:400] for line in lines):
                opened = True
            elif any(line in text for line in lines):
                shown = True
            if x['role'] == 'ask':
                obs = E.unwrap(x['obs'])
                reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
                if isinstance(reply, str) and parsed.get((b['task_id'], reply)) and not parsed[(b['task_id'], reply)].get('ref'):
                    heard = True
        seen = 'opened' if opened else 'shown, not opened' if shown else 'never seen'
        c[(group, kind, seen)] += 1
        c[(group, kind, seen, 'heard')] += heard
        c[(group, kind)] += 1
    del eps
    for k, v in c.items():
        grand[k] += v
print('Failed runs on tasks with a passing order, races ' + ', '.join(sys.argv[3:]) + ': had the run seen an accepted line?')
for group in ('train', 'sasu_v8', 'best five'):
    for kind in ('declined', 'wrong order'):
        n = grand[(group, kind)]
        if not n:
            continue
        parts = []
        for seen in ('opened', 'shown, not opened', 'never seen'):
            m = grand[(group, kind, seen)]
            parts.append(f'{seen} {m} ({m / n:.0%}; heard a requirement in {grand[(group, kind, seen, "heard")]})')
        print(f'   {group:9s} {kind:11s} {n:4d}: ' + '; '.join(parts))
