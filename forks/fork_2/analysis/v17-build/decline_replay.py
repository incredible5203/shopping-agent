"""v17's decline-path judge for DF and V1c (pre-registered in update-plan-agent-v17-2026-12-13.md, section 1).

Two parts.

**1. The race replay**, as `e2-judge/replay/field_own.py`.
- **The state.** Every run of every harvested agent that called a refusal at least once is rebuilt at its first
  refusal call, with its own heard requirements and the cart it held then. A run with an empty cart gets the task's
  sections as its items.
- **The call.** The version's `call_reply` receives that refusal call. The fork's whole decline path runs, with no
  model (model calls return nothing): `refuse_holds` with `decline_hold` and its fill, `order_proven`, `sound_end`
  with `cart_sound` and `proven_picks`, and `complete_cart`.
- **The outcome:**
  - bought (the store ended with a purchase);
  - filled (the cart changed and the call was held; counted as a purchase of that cart, as E2 counted swaps);
  - declined (the refusal reached the store);
  - held (nothing changed).
- **The accounting:**
  - **harm:** a purchase, bought or filled, on a run that passed by declining; or a purchase of a cart not all
    accepted on a run that passed by buying;
  - **rescue:** a purchase of an all-accepted cart on a failed run;
  - "declined" and "held" are neutral.
- **The net** is rescues minus harms, per race, at the steps the run had and with 20 steps left.

**2. The replica fills.** Every recorded decline fill in fork_2's single-task replica runs (`decline_filled`, filled).
- **The rebuild.** As `checks/d123_replay.py` does: the brief, the heard requirements, every record the episode
  names, read in full.
- **The question.** Whether each filled line states every requirement of its item (`states_needs`), and its replica
  label.
- **What DF keeps.** DF fills only stated fits, so it keeps the proven fills and drops the unproven ones. A dropped
  fill that is labelled correct is DF's replica cost.

Usage:
    (in a replay work directory)  python3 -I -B decline_replay.py RACE VERSION [NAME=PATH ...]
    (from the repository root)    python3 -I -B decline_replay.py replica AGENT_PATH
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'e2-judge', 'replay'))
import engine51 as E  # noqa: E402


G = {}


def _init():
    G['V'] = E.Version(G['ver'])


def _home(task, item, secs_now):
    secs = G['ne'][task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item:
        return next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
    if len(allsecs) == 1:
        return next(iter(allsecs))
    return secs[0] if len(secs) == 1 else None


def _own(task, calls, upto, order):
    out = collections.defaultdict(list)
    for c in calls[:upto]:
        x = G['parsed'].get((task, c['reply'])) if c['reply'] else None
        if not x or x['ref']:
            continue
        h = _home(task, x['item'], order)
        if h is None:
            continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[h]:
            out[h].append(need)
    return out


def _act(calls, k, cart, t, left):
    V = G['V']
    keys, ep0 = E.keys_for(V, calls, k)
    secs = {line: (E.section_of(ep0, line) or '') for line in cart}
    order = list(dict.fromkeys(secs.values())) or list(G['ne'][t]['sections'] or [])
    src = _own(t, calls, k, order)
    items = [(s.lower(), s, sum(q for line, q in cart.items() if secs.get(line) == s) or 1, list(src.get(s.lower(), []))) for s in order]
    if not items:
        return 'no items'
    try:
        ep, store = E.build(V, calls, k, items, keys=keys)
    except Exception as ex:
        return f'build error {type(ex).__name__}'
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
    store.cart = dict(cart)
    E.set_cart(ep, cart, 0)
    ep.max_steps = ep.step + left
    refuse = ep.roles.get('refuse')
    row = {'id': 'case', 'function': {'name': refuse, 'arguments': json.dumps({'reason': 'Nothing in the store fits the request.'})}}
    before = {i: q for i, q in store.cart.items() if q}
    try:
        ep.call_reply([row], 0, row, {})
    except Exception as ex:
        return f'call error {type(ex).__name__}'
    after = {i: q for i, q in store.cart.items() if q}
    if store.ended and store.ended[0] == 'bought':
        return ('bought', sorted(i for i, q in store.ended[1].items() if q))
    if store.ended:
        return ('declined', [])
    if after != before and after:
        return ('filled', sorted(after))
    return ('held', [])


def _work(e):
    b = e['body']
    t = b['task_id']
    calls = E.calls_of(b)
    ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
    if not ks:
        return b['family'], None
    k = ks[0]
    cart = E.cart_at(calls, k)
    out = [_act(calls, k, cart, t, left) for left in (max(1, G['maxs'][t] - (calls[k]['step'] - 1)), 20)]
    return b['family'], (b['passed'], b['termination_code'], out, (t, e['agent'], e['run']))


def _label(passed, term, res, task):
    if not isinstance(res, tuple):
        return 'not replayed'
    kind, cart = res
    if kind in ('declined', 'held'):
        return 'neutral'
    allacc = bool(cart) and all(i in G['acc'][task] for i in cart)
    if passed and term == 'declined':
        return 'harm'
    if passed:
        return 'neutral' if allacc else 'harm'
    return 'rescue' if allacc else 'neutral'


def race_part():
    from multiprocessing import Pool
    race, ver = int(sys.argv[1]), sys.argv[2]
    for spec in sys.argv[3:]:
        n, p = spec.split('=', 1)
        E.PATHS[n] = p
    G['ver'] = ver
    G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
    _, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
    eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    G['acc'] = collections.defaultdict(set)
    G['maxs'] = collections.defaultdict(int)
    for e in eps:
        b = e['body']
        if not b:
            continue
        G['maxs'][b['task_id']] = max(G['maxs'][b['task_id']], b['step_count'])
        if b['termination_code'] == 'placed_order' and b['passed']:
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                G['acc'][b['task_id']] |= set(E.cart_at(calls, k))
    todo = [e for e in eps if e['body']]
    counts = [collections.Counter(), collections.Counter()]
    kinds = [collections.Counter(), collections.Counter()]
    rows = []
    with Pool(14, initializer=_init) as pool:
        for fam, r in pool.imap_unordered(_work, todo, chunksize=4):
            if r is None:
                continue
            passed, term, out, info = r
            for j, res in enumerate(out):
                lab = _label(passed, term, res, info[0])
                counts[j][lab] += 1
                kinds[j][(('passed' if passed else 'failed'), res[0] if isinstance(res, tuple) else res)] += 1
                if lab in ('harm', 'rescue') and j == 0:
                    rows.append((lab, info, res))
    print(f'race {race} version {ver}: runs with a refusal call {sum(counts[0].values())}')
    for j, name in enumerate(('at the steps the run had', 'with 20 steps left')):
        net = counts[j]['rescue'] - counts[j]['harm']
        print(f'  {name}: harms {counts[j]["harm"]}, rescues {counts[j]["rescue"]}, net {net:+d}; outcomes {dict(sorted(kinds[j].items()))}')
    for r in sorted(rows, key=lambda x: (x[0], x[1]))[:40]:
        print('   ', r[0], r[1], r[2])
    pickle.dump({'counts': counts, 'kinds': kinds, 'rows': rows}, open(f'decline_replay{race}_{ver}.pkl', 'wb'))


def replica_part():
    import glob
    import runpy
    path = os.path.abspath(sys.argv[2])
    root = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
    d123 = runpy.run_path(os.path.join(root, 'forks', 'fork_2', 'checks', 'd123_replay.py'), run_name='lib')
    m, client = d123['LIB']['load'](path)
    st = d123['RW'].Store.get()
    print(f'replica fills, judged with {os.path.basename(path)}')
    total = collections.Counter()
    for run in sorted(glob.glob(os.path.join(root, 'forks', 'fork_2', 'eval', 'run*-replica*'))):
        for f in sorted(glob.glob(os.path.join(run, 'events', '*.json'))):
            events = json.load(open(f))
            events = events if isinstance(events, list) else events.get('trace') or []
            fills = [e for e in events if isinstance(e, dict) and e.get('kind') == 'decline_filled' and e.get('filled')]
            if not fills:
                continue
            task = os.path.basename(f).split('-', 1)[1][:-5]
            labels = {json.loads(k)[0][0]: v.get('category') for k, v in ((st.tasks.get(task) or {}).get('labels') or {}).get('orders', {}).items()
                      if len(json.loads(k)) == 1}
            ep, _ = d123['build'](m, client, st, task, events)
            for e in fills:
                for line in e.get('lines') or []:
                    proven = ep.states_needs(line, 1) if ep is not None and line in ep.full else None
                    lab = labels.get(line, 'unlabelled')
                    kept = 'kept (proven)' if proven else 'dropped by DF (unproven)' if proven is False else 'not judged (no rebuild)'
                    total[(kept, lab)] += 1
                    print(f'  {os.path.basename(run)} {task} {line}: {kept}; label {lab}')
    print('summary:', dict(total))


if __name__ == '__main__':
    if sys.argv[1] == 'replica':
        replica_part()
    else:
        race_part()
