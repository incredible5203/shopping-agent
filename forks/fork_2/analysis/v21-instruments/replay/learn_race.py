"""Learn one race's roles, checkout keys and carts once (roles_v21.py), save them, and check them: v21 I1-I4, I13.

Writes roles<RACE>.json in the work folder (every later stage loads it) and prints:
  - per world: its status, the view and edit kept, the share of views met, and every role changed from the engine's;
  - checkout replies by class (accepted, refused, unknown) per checkout tool, and placed runs whose accepted checkout
    is found, before and after;
  - the checks, each PASS or FAIL:
      C1  every placed run's accepted checkout is found (I2);
      C2  no checkout reply of a placed run's last call is unknown (I2);
      C3  every world is scored (validated or whole), or is listed as not scored (I4);
      C4  races 49-52 (whose tools engine51's table names): no role of a table name changes, and every final cart of
          an accepted checkout equals the engine's (the repair must not move what was right);
      C5  races 53 and 54: the roles of Wesley's eight names equal his, and final carts at accepted checkouts equal
          his rebuilt carts (notes/review-fork2-v20-wesley-2026-12-15/scripts/replay_roles.py), an independent build.

usage: python3 -I -B learn_race.py REPO_ROOT RACE WORK_DIR
"""
import collections
import copy
import importlib
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, race, work = sys.argv[1], int(sys.argv[2]), sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
bodies = [e['body'] for e in eps if e['body']]
table = dict(E.ROLE)

# before: the engine as built, with its own learn_roles
E.learn_roles(bodies)
before = {}
placed_before = collections.Counter()
for n, b in enumerate(bodies):
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if b.get('termination_code') == 'placed_order':
        placed_before['placed'] += 1
        placed_before['found'] += k is not None
    before[n] = (E.cart_at(calls, k) if k is not None else None)
engine_roles = {**{k: v for k, v in E.DERIVED.items()}}

# learn and install
state = R.learn(E, bodies)
R.save(state, os.path.join(work, f'roles{race}.json'))
print(f'race {race}: {len(bodies)} bodies; success keys added: {state["success_added"] or "none"}')
for fam, r in sorted(state['worlds'].items(), key=lambda kv: str(kv[0])):
    print(f"  world {fam}: {r['status']}; view {r['view']}, edit {r['edit']} {r['meaning'] or ''}; views met {r['share']} of {r['views']}")
    if r['status'] not in ('validated', 'whole'):   # table, failed, unchecked: show the evidence
        print(f"      best trials: {r['trials'][:3]}")
for name, role in sorted(state['relabel'].items()):
    old = table.get(name) or engine_roles.get(name)
    if old != role:
        print(f'  role changed: {name}: {old} -> {role}')

# after
classes = collections.defaultdict(collections.Counter)
placed = collections.Counter()
last_unknown = 0
after = {}
for n, b in enumerate(bodies):
    calls = E.calls_of(b)
    for c in calls:
        if c['role'] == 'buy':
            classes[c['tool']][R.classify(E, c['obs'])] += 1
    k = E.final_buy(calls)
    if b.get('termination_code') == 'placed_order':
        placed['placed'] += 1
        placed['found'] += k is not None
        if calls and R.classify(E, calls[-1]['obs']) == 'unknown':
            last_unknown += 1
    after[n] = (E.cart_at(calls, k) if k is not None else None)
for tool, cnt in sorted(classes.items()):
    print(f'  checkout replies of {tool}: {dict(cnt)}')
print(f"  placed runs {placed['placed']}: accepted checkout found before {placed_before['found']}, after {placed['found']}")

checks = []
checks.append(('C1 every placed run\'s accepted checkout is found', placed['found'] == placed['placed']))
checks.append(('C2 no placed run ends on an unknown checkout reply', last_unknown == 0))
unscored = sorted(str(f) for f, r in state['worlds'].items() if r['status'] not in R.SCORED)
checks.append((f'C3 every world scored (not scored: {unscored or "none"})', not unscored))
if race <= 52:
    moved = [name for name, role in state['relabel'].items() if name in table and table[name] != role]
    differ = sum(1 for n in before if before[n] is not None and after[n] is not None and before[n] != after[n])
    checks.append((f'C4 table roles unchanged (changed: {moved or "none"}); final carts equal to the engine\'s (differ: {differ})', not moved and differ == 0))
else:
    W = os.path.join(root, 'notes/review-fork2-v20-wesley-2026-12-15/scripts')
    sys.path.insert(0, W)
    import replay_roles as WR  # noqa: E402
    mine = {name: state['relabel'].get(name, E.DERIVED.get(name)) for name in WR.ROLES}
    names = {name for name in WR.ROLES if any(c.get('tool_name') == name for b in bodies[:600] for s in (b.get('interaction') or []) for c in (s.get('calls') or []))}
    role_ok = all(mine[n] == WR.ROLES[n] for n in names)
    same = differ = 0
    for n, b in enumerate(bodies):
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        if k is None or not any(c['tool'] in WR.EDITS or c['tool'] == 'my_items' for c in calls):
            continue
        theirs = WR.cart_until(E, calls, k)
        if theirs == E.cart_at(calls, k):
            same += 1
        else:
            differ += 1
    checks.append((f'C5 Wesley\'s roles for {sorted(names)}: {"equal" if role_ok else {n: (mine[n], WR.ROLES[n]) for n in names if mine[n] != WR.ROLES[n]}}; final carts equal to his {same}, differ {differ}', role_ok and differ == 0 and same > 0))
print('checks')
for name, ok in checks:
    print(f"   {'PASS' if ok else 'FAIL'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
