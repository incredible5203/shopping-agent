"""Run the end-path or decline-path race replay (v17-build, unchanged) on the repaired instrument: v21 I1-I6.

What changes, in memory only:
  - roles, checkout keys and carts: roles<RACE>.json (roles_v21.py) is installed, and installed again after each
    `learn_roles` the replay scripts call themselves (otherwise their call would undo it);
  - I4/I5: a run in a world that is not scored, or on a task needs_v21.py marks `unlocated`, is labelled `excluded`
    instead of harm, rescue or neutral, and counted apart;
  - I6, the replay's store refuses: a checkout is refused while the cart holds a line that the run's own observations
    showed unavailable at the replayed point, read from the stock field the replay infers for the run (engine51's
    `infer_keys`: a false flag, or a count of 0 or less). The cart is left as it is, so the agent can recover.
    Before, the store held prices only and accepted every checkout, and an order of a sold-out line could count as a
    rescue; the refined rule of the v20 build stood in for this, and retires with it.
The scripts' outputs (finish_replay<RACE>_<ARM>[_task].pkl, decline_replay<RACE>_<ARM>.pkl) are written in the work
folder, which should be a v21 work folder (pipeline_v21.py's), so the v20 build's outputs stay as they were.

usage (in the work folder): python3 -I -B replay_v21.py REPO_ROOT RACE finish ARM NAME=PATH ... [--task-items]
                            python3 -I -B replay_v21.py REPO_ROOT RACE decline ARM NAME=PATH ...
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, race, part = sys.argv[1], int(sys.argv[2]), sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402
import decline_replay as D  # noqa: E402

state = R.load(E, f'roles{race}.json')
plain_learn = E.learn_roles


def learn_roles(bodies):
    got = plain_learn(bodies)
    R.install(E, state)
    return got


E.learn_roles = learn_roles

# I4, I5: which runs are excluded
eps_meta = pickle.load(open(f'eps{race}.pkl', 'rb'))
world_of = {e['body']['task_id']: e['body'].get('family') for e in eps_meta if e['body']}
del eps_meta
needs = pickle.load(open(f'needs{race}.pkl', 'rb'))
scored = R.scored_worlds(state)
EXCLUDED = {t for t, w in world_of.items() if w not in scored} | {t for t, r in needs.items() if r.get('located') == 'unlocated'}
plain_label = D._label


def label(passed, term, res, task):
    if task in EXCLUDED:
        return 'excluded'
    return plain_label(passed, term, res, task)


D._label = label

# I6: a store that refuses a checkout holding a line the run saw unavailable
plain_build = E.build


def gone_lines(ep):
    sk = ep.stock_key
    if not sk:
        return set()
    out = set()
    for i, row in ep.rows.items():
        v = row.get(sk)
        if v is False or (isinstance(v, int) and not isinstance(v, bool) and v <= 0):
            out.add(i)
    return out


def build(ver, calls, upto, items, max_steps=60, extra_obs=(), keys=None):
    ep, store = plain_build(ver, calls, upto, items, max_steps=max_steps, extra_obs=extra_obs, keys=keys)
    gone = gone_lines(ep)
    respond = store.respond

    def refusing(body):
        name = (body.get('action') or {}).get('name')
        if name == 'checkout' and any(q and i in gone for i, q in store.cart.items()):
            store.step += 1
            store.calls.append(name)
            return {'observation': {'status': 'refused', 'reason': 'That pick is gone: the page shows none left.'},
                    'finished': False, 'step': store.step}
        return respond(body)

    ver.client.handler = refusing
    return ep, store


E.build = build

print(f'race {race}: worlds scored {sorted(map(str, scored))}; tasks excluded {len(EXCLUDED)} '
      f'(world not scored {sum(1 for t, w in world_of.items() if w not in scored)}, unlocated {sum(1 for r in needs.values() if r.get("located") == "unlocated")})', flush=True)
if part == 'finish':
    import finish_replay as F  # noqa: E402
    sys.argv = ['finish_replay.py', str(race)] + sys.argv[4:]
    F.main()
elif part == 'decline':
    sys.argv = ['decline_replay.py', str(race)] + sys.argv[4:]
    D.race_part()
else:
    raise SystemExit(f'unknown part {part}')
