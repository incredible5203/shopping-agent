"""Audit the recorded finish comparisons and let either arm recover from stock refusals.

Run from private/oro with the trusted local replay directory as the first argument.
Only the frozen local agents run. Recorded public episodes supply observations.
"""
from collections import Counter
import gc
import multiprocessing as mp
from pathlib import Path
import pickle
import sys

fork = Path('forks/fork_2').resolve()
sys.path[:0] = [str(fork / 'analysis' / p) for p in ('v17-build', 'e2-judge/replay')]
import engine51 as E
import finish_replay as F

versions = ('v19', 'v20')
for v in versions:
    E.PATHS[v] = str(fork / f'agent_{v}.py')
G = F.G
original = E.build


def init():
    global agents
    agents = {v: E.Version(v) for v in versions}


def stock_build(*args, **kw):
    ep, store = original(*args, **kw)

    def serve(body):
        if body['action']['name'] == 'checkout' and any(store.cart.get(i, 0) > 0 for i in blocked):
            store.step += 1
            store.calls.append('checkout')
            return {'finished': False, 'step': store.step,
                    'observation': {'status': 'refused', 'reason': 'An item is out of stock.'}}
        return store.respond(body)

    G['V'].client.handler = serve
    return ep, store


def bought(out):
    return isinstance(out, tuple) and out[0] in ('bought', 'filled')


def value(out, passed, term, accepted, gone=()):
    if not bought(out):
        return 0
    ok = bool(out[1]) and all(i in accepted and i not in gone for i in out[1])
    if passed:
        return -int(term == 'declined' or not ok)
    return int(ok)


def scan(key):
    global blocked
    task = key[0]
    calls = E.calls_of(bodies[key])
    k = E.final_buy(calls)
    if k is None:
        k = next((i for i, c in enumerate(calls) if c['role'] == 'refuse'), len(calls) - 1)
    cart = E.cart_at(calls, k)
    keys, ep = E.keys_for(agents['v20'], calls, k)
    blocked = set(ep.unavailable) | set(ep.gone)
    changed = False
    affected = set()
    for a, b in records:
        x, y = a['per_run'][key], b['per_run'][key]
        assert x[:2] == y[:2]
        changed |= x != y
        for out in x[2] + y[2]:
            if bought(out):
                affected.update(blocked.intersection(out[1]))
    if not changed and not affected:
        return
    unconfirmed = {i for i in affected if ep.rows.get(i, {}).get(keys[1]) is not False}
    rows = []
    for mode, pair in enumerate(records):
        G['task_items'] = bool(mode)
        for j, left in enumerate((None, 20)):
            row = []
            for v, rec in zip(versions, pair):
                G['V'] = agents[v]
                passed, term, outs = rec['per_run'][key]
                args = (passed, term, rec['acc'].get(task, set()))
                E.build = original
                control = F._act(calls, k, cart, task, left)
                assert control == outs[j], (v, key, mode, j, control, outs[j])
                E.build = stock_build
                strict = F._act(calls, k, cart, task, left)
                E.build = original
                assert isinstance(strict, tuple), strict
                row.extend([value(control, *args), value(control, *args, blocked),
                            value(strict, *args), strict[0], control != strict])
            rows.append(row)
    return key, changed, bool(affected), sorted(unconfirmed), rows


def audit(base, race):
    global bodies, records

    def load(stem):
        with (base / f'replay{race}' / f'{stem}.pkl').open('rb') as stream:
            return pickle.load(stream)

    records = [[load(f'finish_replay{race}_{v}{tag}') for v in versions] for tag in ('', '_task')]
    runs = set(records[0][0]['per_run'])
    for a, b in records:
        assert set(a['per_run']) == set(b['per_run']) == runs and a['acc'] == b['acc']
    G['ne'] = load(f'needs{race}')
    _, G['parsed'], _ = load(f'parsed{race}')
    bodies = {(e['body']['task_id'], e['agent'], e['run']): e['body']
              for e in load(f'eps{race}') if e['body']}
    E.learn_roles(list(bodies.values()))
    with mp.get_context('fork').Pool(7, initializer=init) as pool:
        cases = [r for r in pool.imap(scan, sorted(runs), chunksize=8) if r]
    print(f'race {race}  runs {len(runs)}  changed {sum(r[1] for r in cases)}  '
          f'stock flagged {sum(r[2] for r in cases)}  rerun {len(cases)}  '
          f'without final false on inferred key {sum(bool(r[3]) for r in cases)}')
    for cell in range(4):
        mode, j = divmod(cell, 2)
        totals = []
        for arm, rec in enumerate(records[mode]):
            counts = rec['counts'][j]
            net = counts['rescue'] - counts['harm']
            delta = Counter()
            ends = Counter()
            for key, changed, affected, uncertain, rows in cases:
                raw, post, strict, end, moved = rows[cell][5 * arm:5 * arm + 5]
                delta['post'] += post - raw
                delta['strict'] += strict - raw
                if moved:
                    ends[end] += 1
                if strict != post:
                    print('  score change on recovery', cell, versions[arm], key, post, strict, end)
            totals.append((net, net + delta['post'], net + delta['strict'], dict(sorted(ends.items()))))
        print(' ', ('cart', 'task')[mode], ('min', '20')[j], *totals)
    bodies.clear()


if __name__ == '__main__':
    print('Each arm v19 then v20 shows original net, symmetric stock net, stock refusal net, changed endings.')
    for race in range(49, 54):
        if race > 49:
            print(flush=True)
        audit(Path(sys.argv[1]), race)
        gc.collect()
