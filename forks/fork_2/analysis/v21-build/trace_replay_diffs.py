"""Trace the race-replay runs whose endings differ between v20 and v21 (the v21 judge's stop, plan section 4 item 6).

For one race and path, the runs to trace are read from the saved replays in the v21 work folder: the decline path's
rescues and harms v20 has and v21 has not (and back), or the end path's differing endings. Each is replayed again with
both arms on the repaired instrument (roles<RACE>.json installed, the refusing store), the agent's own trace kept, and
v21's trace entries of the changed paths printed, so the first decision that parts the arms can be read.

usage (in the race's v21 work folder): python3 -I -B trace_replay_diffs.py REPO_ROOT RACE decline|task [LIMIT]
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, race, part = sys.argv[1], int(sys.argv[2]), sys.argv[3]
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 12
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402
import decline_replay as D  # noqa: E402
import finish_replay as F  # noqa: E402

state = R.load(E, f'roles{race}.json')
plain_build = E.build
LAST = {}


def build(ver, calls, upto, items, max_steps=60, extra_obs=(), keys=None):
    ep, store = plain_build(ver, calls, upto, items, max_steps=max_steps, extra_obs=extra_obs, keys=keys)
    sk = ep.stock_key
    gone = {i for i, r in ep.rows.items() if sk and (r.get(sk) is False or (isinstance(r.get(sk), int) and not isinstance(r.get(sk), bool) and r.get(sk) <= 0))}
    respond = store.respond

    def refusing(body):
        if (body.get('action') or {}).get('name') == 'checkout' and any(q and i in gone for i, q in store.cart.items()):
            store.step += 1
            return {'observation': {'status': 'refused', 'reason': 'That pick is gone: the page shows none left.'}, 'finished': False, 'step': store.step}
        return respond(body)
    ver.client.handler = refusing
    LAST.setdefault('ep', ep)   # the first build of a run: the replay at the run's own steps (index 0)
    LAST.setdefault('store', store)
    return ep, store


E.build = build
E.PATHS['v20'] = os.path.join(root, 'forks/fork_2/agent_v20.py')
E.PATHS['v21'] = '/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-stages/agent_v21_f.py'
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
E.learn_roles([e['body'] for e in eps if e['body']])
R.install(E, state)
D.G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
_, D.G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
D.G['acc'] = collections.defaultdict(set)
D.G['maxs'] = collections.defaultdict(int)
for e in eps:
    b = e['body']
    if not b:
        continue
    D.G['maxs'][b['task_id']] = max(D.G['maxs'][b['task_id']], b['step_count'])
    if b['termination_code'] == 'placed_order' and b['passed']:
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        if k is not None:
            D.G['acc'][b['task_id']] |= set(E.cart_at(calls, k))
by_run = {(e['body']['task_id'], e['agent'], e['run']): e for e in eps if e['body']}
if part == 'decline':
    a, b = (pickle.load(open(f'decline_replay{race}_{v}.pkl', 'rb'))['rows'] for v in ('v20', 'v21'))
    sa, sb = ({(r[0], r[1]) for r in rows} for rows in (a, b))
    runs = [(lab, info, 'v20 only') for lab, info in sorted(sa - sb)] + [(lab, info, 'v21 only') for lab, info in sorted(sb - sa)]
else:
    D.G['task_items'] = True
    a, b = (pickle.load(open(f'finish_replay{race}_{v}_task.pkl', 'rb'))['per_run'] for v in ('v20', 'v21'))
    runs = [('differs', run, '') for run in a if run in b and a[run][2] != b[run][2]]
KINDS = ('end_faults', 'end_counts_fixed', 'end_count_skipped', 'end_cart_changed', 'checkout_refused', 'proven_order', 'proven_order_refused',
         'proven_order_no_room', 'proven_order_held', 'proven_order_unmatched', 'forced_buy', 'forced_buy_held', 'refusal_stands', 'count_fix_refused',
         'decline_filled', 'sound_end', 'forced_refuse', 'cart_refused')
print(f'race {race}, {part}: runs to trace {len(runs)}')
for lab, info, side in runs[:limit]:
    e = by_run[info]
    out = {}
    for v in ('v20', 'v21'):
        D.G['ver'] = v
        D._init()
        LAST.clear()
        if part == 'decline':
            fam, r = D._work(e)
            res = r[2][0] if r else None
        else:
            fam, r = F._work(e)
            res = r[2][0] if r else None
        ep = LAST.get('ep')
        out[v] = (res, [(t.get('kind'), {k: str(t.get(k))[:70] for k in ('faults', 'broken', 'ground', 'picks', 'why', 'basket') if k in t}) for t in (ep.trace if ep else []) if t.get('kind') in KINDS])
    print(f'\n{lab} {info} ({side}); passed {e["body"]["passed"]}')
    for v in ('v20', 'v21'):
        print(f'   {v}: {out[v][0]}')
        print(f'      trace: {json.dumps(out[v][1])[:700]}')
