"""How many refused checkouts, and how many distinct refusal messages, each of races 49-54 holds: the v22 plan's split.

For the review of the v22 plan draft. Principle 1 and instrument I17 develop the new refusal reader on races 49-51 and
judge it on races 52-54, held out. This counts, per race, the checkout calls the builder's repaired instrument classifies
as refused, the messages they carry, the distinct message texts, and how many of those texts also occur in another race
(a text met in development and in the held-out set does not test the reader), and how many lines the refused carts
held. Read only; the builder's v21 replay
folders (eps<RACE>.pkl, roles<RACE>.json).

usage: python3 -I -B refusal_split.py REPO_ROOT WORK_ROOT RACE [RACE ...]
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

texts = {}
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    refused, messages, runs = 0, collections.Counter(), 0
    lines = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        runs += 1
        calls = E.calls_of(b)
        for k, c in enumerate(calls):
            if c['role'] == 'buy' and R.classify(E, c['obs']) == 'refused':
                refused += 1
                lines[len(E.cart_at(calls, k))] += 1
                o = E.unwrap(c['obs'])
                found = o.get('refusal') if isinstance(o, dict) else None
                found = found if isinstance(found, list) else [found] if isinstance(found, str) else []
                for t in found:
                    if isinstance(t, str):
                        messages[t] += 1
    texts[race] = set(messages)
    del eps
    print(f'race {race}: runs {runs}; refused checkout calls {refused}; messages {sum(messages.values())}; distinct texts {len(messages)}; '
          f'the refused cart\'s lines {dict(sorted(lines.items()))}')
races = sorted(texts)
for race in races:
    shared = sorted(r for r in races if r != race and texts[race] & texts[r])
    print(f'race {race}: distinct texts also seen in another race: {sum(1 for t in texts[race] if any(t in texts[r] for r in races if r != race))} (races {shared})')
