"""The replay engine's learned roles on a race the name table does not know (v20 plan, I2).

engine51.learn_roles reads each world's tools from the race's own bodies. validate_roles.py (v17 build) checks it
against the name table on races 49-52; race 53's names are not in the table, so this script checks what the replay
needs instead: every role it uses is learned, and the last call of every placed or declined run reads as buy or
refuse. Offline; reads a replay work directory's epsNN.pkl.

Usage:  python3 -I -B roles_check.py RACE WORK_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'e2-judge', 'replay'))
import engine51 as E  # noqa: E402

race, work = sys.argv[1], sys.argv[2]
bodies = [e['body'] for e in pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb')) if e['body']]
learned = E.learn_roles(bodies)
byrole = collections.defaultdict(list)
for name, role in learned.items():
    byrole['mode tool ' + str(role) if isinstance(role, tuple) else role].append(name)
for role, names in sorted(byrole.items()):
    print(f'race {race} {role}: {sorted(names)}')
ok = total = 0
for b in bodies:
    if b.get('termination_code') not in ('placed_order', 'declined'):
        continue
    calls = [c for s in b.get('interaction') or [] for c in s.get('calls') or []]
    if not calls:
        continue
    role = learned.get(calls[-1].get('tool_name'))
    if isinstance(role, tuple) and isinstance(role[1], dict):
        role = role[1].get(str((calls[-1].get('args') or {}).get(role[0])))
    total += 1
    ok += role == ('buy' if b.get('termination_code') == 'placed_order' else 'refuse')
need = {'buy', 'refuse', 'cart', 'ask', 'search', 'open'}
have = {r for r in learned.values() if isinstance(r, str)} | {v for r in learned.values() if isinstance(r, tuple) for v in r[1].values()}
print(f'race {race}: roles the replay needs and lacks: {sorted(need - have) or "none"}; '
      f'last call of placed or declined runs read as buy or refuse: {ok} of {total}')
