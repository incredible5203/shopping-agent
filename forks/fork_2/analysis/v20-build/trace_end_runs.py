"""Trace the end-path replay of chosen runs on any arm: what A and B did (end_counts_fixed, end_faults,
proven_order) and the ending. Offline; built on analysis/v17-build/finish_replay.py's own rebuild.

Usage (in a replay work directory):  python3 -I -B trace_end_runs.py RACE ARM=PATH TASK:AGENT:RUN [...]
"""
import os
import pickle
import sys

sys.dont_write_bytecode = True
V17 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v17-build')
sys.path.insert(0, V17)
sys.path.insert(0, os.path.join(V17, '..', 'e2-judge', 'replay'))
import decline_replay as D  # noqa: E402
import engine51 as E  # noqa: E402
import finish_replay as F  # noqa: E402

race = int(sys.argv[1])
arm, path = sys.argv[2].split('=', 1)
E.PATHS[arm] = path
G = F.G
G['ver'] = arm
G['task_items'] = False
G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
_, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
E.learn_roles([e['body'] for e in eps if e['body']])
D._init()
want = [tuple(s.split(':')) for s in sys.argv[3:]]
orig_build = E.build
holder = {}


def build(*a, **k):
    ep, store = orig_build(*a, **k)
    holder['ep'] = ep
    return ep, store


E.build = build
for e in eps:
    b = e['body']
    if not b or (b['task_id'], e['agent'], str(e['run'])) not in want:
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        k = ks[0] if ks else len(calls) - 1
    cart = E.cart_at(calls, k)
    out = F._act(calls, k, cart, b['task_id'], None)
    ep = holder.get('ep')
    print(f"== {b['task_id']} {e['agent']} {e['run']}: cart {cart} -> {out}")
    if ep is not None:
        print('   needs:', ep.needs_now(), '| budget:', ep.budget, ep.brief.get('budget_scope'))
        for x in ep.trace:
            if isinstance(x, dict) and x.get('kind') in ('end_counts_fixed', 'end_faults', 'proven_order', 'proven_order_held', 'proven_order_unmatched', 'forced_buy', 'filled_line', 'short_cart_refused'):
                print('   ', {kk: str(v)[:160] for kk, v in x.items() if kk != 'at'})
