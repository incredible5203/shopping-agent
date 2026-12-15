"""Audit the unmodified public race replay engine's checkout/cart coverage.

Usage from private/oro
    python3 -I -B cart-coverage-Codex.py forks/fork_2 RACE REPLAY_DIR

Read only trusted eps<RACE>.pkl rebuilt from the released JSON by the local
pipeline. No agent is loaded. Each invocation audits exactly one race, so
learned tool names cannot carry over from another race. A cart total above
50 units is a diagnostic flag. There is no assumption of a 50-unit limit.
"""
import collections
import json
import pickle
import sys
from pathlib import Path

fork, race, work = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(fork.resolve() / 'analysis' / 'e2-judge' / 'replay'))
import engine51 as E

with (work / f'eps{race}.pkl').open('rb') as f:
    eps = pickle.load(f)
bodies = [e['body'] for e in eps if e['body']]
roles = E.learn_roles(bodies)
counts = collections.Counter()
groups = collections.defaultdict(collections.Counter)
totals = collections.Counter()
for b in bodies:
    calls = E.calls_of(b)
    counts.update(c['tool'] for c in calls)
    if b['termination_code'] != 'placed_order':
        continue
    tool = calls[-1]['tool'] if calls else '(no calls)'
    k = E.final_buy(calls)
    row = {'placed': 1, 'passed': int(b['passed']), 'final_buy': int(k is not None)}
    if k is None and calls:
        final = E.unwrap(calls[-1]['obs'])
        if isinstance(final, dict):
            for key, value in final.items():
                if value is True:
                    row['unrecognized_positive_' + key] = 1
    if k is not None:
        cart = E.cart_at(calls, k)
        large = sum(cart.values()) > 50
        row.update(empty=int(not cart), passed_empty=int(not cart and b['passed']),
                   over_50=int(large), passed_over_50=int(large and b['passed']))
    groups[tool].update(row)
    totals.update(row)
print(f'race {race}  episodes {len(eps)}  bodies {len(bodies)}')
for tool, n in sorted(counts.items()):
    role = E.ROLE.get(tool) or E.MODE_ROLE.get(tool) or roles.get(tool)
    print(f'  {tool}: {n} calls, role {role}')
for name, data in [*sorted(groups.items()), ('all', totals)]:
    print(name, json.dumps(dict(data), sort_keys=True))
