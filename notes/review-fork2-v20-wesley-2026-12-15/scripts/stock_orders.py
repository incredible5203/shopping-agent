"""What became of race runs that ordered a line they had seen go out of stock.

For the v20 review. The build's race replays lost two "rescues" because v20 does not order a line the run's own
observations showed out of stock or unorderable, while the replay's store, which holds prices only, lets v19 order
it. The builder's refined rule says such an order fails at the store, so it cannot rescue a failing run. That is a
claim about the race's store, and the races' own runs can test it: among the runs of every harvested agent that
did place an order, those whose ordered cart held a line the run had seen become unavailable, and whether they
passed.

"Seen unavailable" is taken as the fork's agent takes it: the run's observations are replayed through the agent's
own `absorb` up to the final checkout (the build's engine, analysis/e2-judge/replay/engine51.py), and a line counts
when it is in `unavailable` or `gone` there. The work folders are the builder's replay folders (read only).

With --attempts every checkout call of every run is read, accepted or not: whether the cart then held a line seen
unavailable, and what the store answered.

With --fixed the roles and carts of replay_roles.py are applied first; races 53 and 54 need it (role_survey.py).

usage: python3 -I -B stock_orders.py REPO_ROOT WORKROOT AGENT_PATH [--attempts] [--fixed] RACE [RACE ...]
"""
import collections
import os
import pickle
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
root, work, agent = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3])
V17 = os.path.join(root, 'forks/fork_2/analysis/v17-build')
sys.path.insert(0, V17)
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import decline_replay as D  # noqa: E402
import engine51 as E  # noqa: E402
import finish_replay as F  # noqa: E402

if '--fixed' in sys.argv:   # races 53 and 54: the roles and carts of replay_roles.py (see there)
    sys.argv.remove('--fixed')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import replay_roles  # noqa: E402
    replay_roles.apply(E)
E.PATHS['arm'] = agent
G = F.G


def look(e):
    b = e['body']
    calls = E.calls_of(b)
    if not calls:
        return None
    k = E.final_buy(calls)
    if k is None:
        return None
    try:
        keys, ep0 = E.keys_for(G['V'], calls, k)
    except Exception as ex:
        return ('error', type(ex).__name__)
    gone = set(ep0.unavailable) | set(ep0.gone)
    cart = E.cart_at(calls, k)
    held = sorted(i for i in cart if i in gone)
    return (bool(b['passed']), b.get('termination_code'), b.get('failure_category'), held, len(cart), b['task_id'], e['agent'], e['run'])


def attempts(e):
    b = e['body']
    calls = E.calls_of(b)
    out = []
    for k, c in enumerate(calls):
        if c['role'] != 'buy':
            continue
        try:
            keys, ep0 = E.keys_for(G['V'], calls, k)
        except Exception:
            continue
        gone = set(ep0.unavailable) | set(ep0.gone)
        cart = E.cart_at(calls, k)
        held = sorted(i for i in cart if i in gone)
        obs = E.unwrap(c['obs'])
        refused = isinstance(obs, dict) and 'refusal' in obs
        out.append((bool(held), E.ok_finish(c['obs']), refused, str(obs)[:160] if held else '', bool(b['passed']), b['task_id'], e['agent'], e['run'], k, len(cart)))
    return out


ATTEMPTS = '--attempts' in sys.argv
for race in [int(r) for r in sys.argv[4:] if r != '--attempts']:
    os.chdir(os.path.join(work, f'replay{race}'))
    G['ver'] = 'arm'
    G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
    _, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
    eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    if ATTEMPTS:
        with Pool(12, initializer=D._init) as pool:
            rows = [r for part in pool.imap_unordered(attempts, [e for e in eps if e['body']], chunksize=8) for r in part]
        with_gone = [r for r in rows if r[0]]
        clean = [r for r in rows if not r[0]]
        print(f'race {race}: checkout calls {len(rows)}')
        print(f'   the cart held no line seen unavailable: {len(clean)} calls; accepted {sum(r[1] for r in clean)}, refused {sum(r[2] for r in clean)}')
        print(f'   the cart held a line seen unavailable:  {len(with_gone)} calls; accepted {sum(r[1] for r in with_gone)}, refused {sum(r[2] for r in with_gone)}; '
              f'of the accepted, in runs that passed {sum(1 for r in with_gone if r[1] and r[4])}')
        for r in with_gone[:14]:
            print(f'      {r[5]} {r[6]} run {r[7]} call {r[8]}: accepted {r[1]}, refused {r[2]}, run passed {r[4]}, cart of {r[9]} | {r[3]}')
        continue
    todo = [e for e in eps if e['body'] and e['body'].get('termination_code') == 'placed_order']
    with Pool(12, initializer=D._init) as pool:
        got = [r for r in pool.imap_unordered(look, todo, chunksize=8) if r]
    errors = [r for r in got if r[0] == 'error']
    rows = [r for r in got if r[0] != 'error']
    with_gone = [r for r in rows if r[3]]
    clean = [r for r in rows if not r[3]]
    cats = collections.Counter(r[2] for r in with_gone if not r[0])
    print(f'race {race}: runs that placed an order {len(todo)}; rebuilt {len(rows)} (errors {len(errors)})')
    print(f'   the ordered cart held no line seen unavailable: {len(clean)} runs, passed {sum(r[0] for r in clean)} ({sum(r[0] for r in clean) / max(1, len(clean)):.0%})')
    print(f'   the ordered cart held a line seen unavailable:  {len(with_gone)} runs, passed {sum(r[0] for r in with_gone)}'
          + (f' ({sum(r[0] for r in with_gone) / len(with_gone):.0%}); failure categories of the others: {dict(cats)}' if with_gone else ''))
    for r in sorted(with_gone, key=lambda r: (not r[0], r[5]))[:12]:
        print(f'      {r[5]} {r[6]} run {r[7]}: passed {r[0]}; lines seen unavailable {r[3]} of a cart of {r[4]}; {r[2]}')
