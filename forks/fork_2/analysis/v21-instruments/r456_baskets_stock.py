"""R4, R5 and R6 of the v21 plan, from the race bodies of races 49-54 with the repaired roles. Read-only.

R4  Does a passing order ever let one listing serve two items of a task? For tasks with two or more sections (the
    located sections of needs_v21.py), the final cart of every passing order: as many listings as sections, fewer
    (one listing for two items), or a listing held at two units or more. It decides B3's sharing rule. (The request
    text, and so any "different" or "another", is not in the public bodies.)
R5  How often does the agent's own stock reading run without a stock key, and does a flip of another field mark a line
    unavailable (v20's `absorb`: with no stock key, any true-to-false flip counts)? For every run, v20's own state at
    the run's last decisive call is rebuilt from its observations (engine51.keys_for), and its `unavailable` lines are
    compared with the lines the stock field the replay infers shows unavailable. It decides whether S1 is repaired.
R6  Are cart writes refused in races, and on what grounds? Every call of a cart tool whose reply is a refusal or an
    error, by world, with its text. It decides A1's add-before-drop order and the fixture store's cases.

usage: python3 -I -B r456_baskets_stock.py REPO_ROOT WORK_ROOT RACE [RACE ...]   (WORK_ROOT holds v21-replay<RACE>/)
"""
import collections
import json
import os
import pickle
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

E.PATHS['v20'] = os.path.join(root, 'forks/fork_2/agent_v20.py')
G = {}


def _init():
    G['V'] = E.Version('v20')


def r5_run(body):
    calls = E.calls_of(body)
    if not calls:
        return None
    k = E.final_buy(calls)
    if k is None:
        ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        k = ks[0] if ks else len(calls) - 1
    try:
        (pk, sk), ep0 = E.keys_for(G['V'], calls, k)
    except Exception as ex:
        return ('error', type(ex).__name__)
    own = ep0.stock_key
    flagged = set(ep0.unavailable)
    by_field = {i for i, row in ep0.rows.items() if sk and (row.get(sk) is False or (isinstance(row.get(sk), int) and not isinstance(row.get(sk), bool) and row.get(sk) <= 0))}
    other = sorted(flagged - by_field)
    keys = collections.Counter(k2 for i in other for k2, v in (ep0.rows.get(i) or {}).items() if v is False)
    return ('ok', body.get('family'), own, sk, len(flagged), len(other), dict(keys))


for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    needs = pickle.load(open(os.path.join(work, f'needs{race}.pkl'), 'rb'))
    bodies = [e['body'] for e in eps if e['body']]
    # R4
    shape = collections.Counter()
    for b in bodies:
        if not (b.get('passed') and b.get('termination_code') == 'placed_order'):
            continue
        n = needs.get(b['task_id'], {})
        secs = n.get('sections') or []
        if n.get('located') != 'located' or len(secs) < 2:
            continue
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        cart = E.cart_at(calls, k) if k is not None else {}
        lines = {i: q for i, q in cart.items() if q > 0}
        if len(lines) == len(secs):
            shape['as many listings as items'] += 1
        elif len(lines) < len(secs):
            shape['fewer listings than items'] += 1
        else:
            shape['more listings than items'] += 1
        if any(q >= 2 for q in lines.values()):
            shape['a listing at 2 units or more'] += 1
    print(f'race {race}, R4: passing orders on tasks of 2+ located sections: {dict(shape)}')
    # R6
    refused = collections.defaultdict(collections.Counter)
    texts = collections.Counter()
    writes = collections.Counter()
    for b in bodies:
        for c in E.calls_of(b):
            if c['role'] != 'cart':
                continue
            writes[b.get('family')] += 1
            if not R.edit_ok(E, c['obs']):
                o = E.unwrap(c['obs'])
                inner = R.inner_of(E, c['obs'])
                text = (o.get('refusal') if isinstance(o, dict) and 'refusal' in o else inner.get('error') if isinstance(inner, dict) else None)
                text = ' | '.join(text) if isinstance(text, list) else str(text)
                refused[b.get('family')]['refused'] += 1
                texts[text[:140]] += 1
    for w in sorted(writes, key=str):
        print(f'race {race}, R6: world {w}: cart writes {writes[w]}, refused {refused[w]["refused"]}')
    for t, n in texts.most_common(6):
        print(f'      {n}  {t}')
    # R5
    with Pool(14, initializer=_init) as pool:
        out = [r for r in pool.imap_unordered(r5_run, bodies, chunksize=8) if r]
    ok = [r for r in out if r[0] == 'ok']
    no_key = sum(1 for r in ok if not r[2])
    flagged = sum(1 for r in ok if r[4])
    other = [r for r in ok if r[5]]
    keys = collections.Counter()
    for r in other:
        keys.update(r[6])
    print(f'race {race}, R5: runs rebuilt {len(ok)} (errors {len(out) - len(ok)}); v20\'s own stock key unknown in {no_key}; '
          f'runs with a line v20 holds unavailable {flagged}; of them with a line the stock field does not show unavailable {len(other)}; '
          f'the false fields on those lines {dict(keys.most_common(6))}')
