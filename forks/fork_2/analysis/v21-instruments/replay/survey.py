"""What the replay engine (engine51, as built) makes of each world's tools, and what the bodies say: v21 phase I survey.

For one race (eps<RACE>.pkl in the work folder): per world, each tool with the role engine51 gives it after its own
`learn_roles`, the number of calls, its argument shapes (an id-valued argument, an integer, a short string with few
values), and for checkout tools the keys set to true in the replies of runs the harvest marks `placed_order`, with how
many of those runs engine51's `final_buy` finds. Read-only.

usage: python3 -I -B survey.py REPO_ROOT RACE WORK_DIR
"""
import collections
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, race, work = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402

PIDS = re.compile(r'p-[0-9a-f]{12}')
eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
bodies = [e['body'] for e in eps if e['body']]
E.learn_roles(bodies)
tools = collections.defaultdict(lambda: collections.defaultdict(lambda: {'n': 0, 'role': None, 'args': collections.Counter(), 'enum': collections.defaultdict(set)}))
buy_true = collections.defaultdict(collections.Counter)
placed = collections.Counter()
found = collections.Counter()
for b in bodies:
    fam = b.get('family')
    calls = E.calls_of(b)
    for c in calls:
        t = tools[fam][c['tool']]
        t['n'] += 1
        t['role'] = c['role'] if t['role'] in (None, c['role']) else 'mixed'
        for k, v in (c['args'] or {}).items():
            kind = 'id' if isinstance(v, str) and PIDS.fullmatch(v) else 'int' if isinstance(v, int) and not isinstance(v, bool) else \
                'list' if isinstance(v, list) else 'str' if isinstance(v, str) else type(v).__name__
            t['args'][f'{k}:{kind}'] += 1
            if kind == 'str' and len(v) <= 24:
                t['enum'][k].add(v)
    if b.get('termination_code') == 'placed_order' and calls:
        last = calls[-1]
        placed[(fam, last['tool'])] += 1
        found[(fam, last['tool'])] += E.final_buy(calls) is not None
        obs = E.unwrap(last['obs'])
        inner = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
        if isinstance(inner, dict):
            for k, v in inner.items():
                if v is True:
                    buy_true[(fam, last['tool'])][k] += 1
print(f'race {race}: {len(bodies)} bodies')
for fam in sorted(tools, key=str):
    print(f'\nworld {fam}')
    for name, t in sorted(tools[fam].items(), key=lambda kv: -kv[1]['n']):
        enums = {k: sorted(v)[:6] for k, v in t['enum'].items() if 1 < len(v) <= 6}
        print(f"   {name:24} role {str(t['role']):10} calls {t['n']:6}  args {dict(t['args'].most_common(5))}" + (f'  few values {enums}' if enums else ''))
    for key in sorted(k for k in placed if k[0] == fam):
        print(f'   checkout by {key[1]}: placed runs {placed[key]}, found by final_buy {found[key]}; keys true in its replies {dict(buy_true[key].most_common(4))}')
