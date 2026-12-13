"""Validate the replay engine's learned roles (engine51.learn_roles) against its name table on races 49-52.

For each race, the table is hidden, the roles are learned from the race's bodies alone, and each learned role is
compared with the table's. The roles that matter for the replay are buy, refuse, cart, cart_view, ask, search and
open. The table's 'offer' and 'browse' are reading roles that the learner reads as 'open' and 'search'.

Usage (from a replay work directory root holding r49..r52/epsNN.pkl): python3 -I -B validate_roles.py WORKROOT
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'e2-judge', 'replay'))
import engine51 as E  # noqa: E402

ROOT = sys.argv[1]
SAME = {('offer', 'open'), ('browse', 'search'), ('finish', 'buy'), ('finish', 'refuse')}
TABLE, MODES = dict(E.ROLE), dict(E.MODE_ROLE)
for race in (49, 50, 51, 52):
    eps = pickle.load(open(os.path.join(ROOT, f'r{race}', f'eps{race}.pkl'), 'rb'))
    bodies = [e['body'] for e in eps if e['body']]
    names = collections.Counter(c.get('tool_name') for b in bodies for s in b.get('interaction') or [] for c in s.get('calls') or [])
    E.ROLE, E.MODE_ROLE = {}, {}
    E.DERIVED.clear(); E.DERIVED_MODE.clear()
    learned = E.learn_roles(bodies)
    E.ROLE, E.MODE_ROLE = TABLE, MODES
    agree, differ, missing = 0, [], []
    for name, n in names.most_common():
        want = MODES.get(name) or TABLE.get(name)
        got = learned.get(name)
        if want is None:
            continue
        if isinstance(want, tuple) or isinstance(got, tuple):
            ok = isinstance(want, tuple) and isinstance(got, tuple) and want[0] == got[0] and want[1] == got[1]
        else:
            ok = got == want or (want, got) in SAME
        if ok:
            agree += 1
        elif got is None:
            missing.append((name, want, n))
        else:
            differ.append((name, want, got, n))
    print(f'race {race}: {len(names)} tool names; agree {agree}; differ {differ}; not learned {missing}')
