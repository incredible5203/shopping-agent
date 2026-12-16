"""Check recorded scope B baskets, using only local files and the replica.
Run python3 -I -B duplicate_audit.py from any directory. No model or API calls.
An assertion failure means the input or an accounting check failed.
The report and the JSON show observed findings, including overbuys.
"""
import json
import os
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
WAVE = REPO.parents[1] / 'local-runs/anthony-2026-12-16/f3v7b/f3v7-j5'
sys.path[:0] = [str(REPO / 'tests'), str(REPO / 'forks/fork_1')]
sys.dont_write_bytecode = True
os.environ['REPLICA_SHOPPER_SEED'] = '0'
import r20_replica_world as rw
import replica_basket as rb

BUILD = '99f901c7723dcd7f43a7be5c23a94f64cfd9dcce'
ARTIFACT = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
CELLS = dict(A=30, B=30, C=30, D=30, K2=13, K3=9, K4=6, K5=5, KL2=13, KL3=9)
EDITS = {'put_quantity', 'stash_to_cart', 'SetToCart'}
STORE = rw.Store.get()


def read(path):
    return json.loads(path.read_text())


def product(pid):
    row = rb._row(STORE, pid)
    assert row['id'] == pid and row['price'] is not None
    return row


def decode(raw, before):
    """Expand raw writes independently. Several-line writes replace the whole cart."""
    a = raw['args']
    for rows, id_key, qty_key in [('BasketLines', 'ChosenListingId', 'LineNumber'), ('fullRows', 'item', 'lineNumber')]:
        if rows in a:
            lines = [(line[id_key], line[qty_key]) for line in a[rows]]
            return +Counter(dict(lines)), lines, True
    cart = before.copy()
    if raw['name'] == 'put_quantity':
        key = a['article']
        qty = a['count_needed'] * {'plus': 1, 'discard': -1}[a['verb_type']]
        cart[key] += qty
    elif raw['name'] == 'stash_to_cart':
        key, qty = a['listing_number'], a['number_wanted']
        cart[key] = qty
    else:
        key, qty = a['ChosenListingId'], a['AmountTotal']
        cart[key] = qty
    return +cart, [(key, qty)], False


def assess(cart, goals):
    by_aisle = {}
    for pid, qty in cart.items():
        by_aisle.setdefault(product(pid)['aisle_name'], {})[pid] = qty
    result = []
    for goal in goals:
        items = by_aisle.pop(goal['aisle'], {})
        units = sum(items.values())
        cost = sum(product(pid)['price'] * qty for pid, qty in items.items())
        result.append(dict(**goal, lines=items, units=units, cents=cost,
                           over_units=max(0, units - goal['wanted']),
                           over_cents=max(0, cost - goal['budget'])))
    return result, by_aisle


def inspect(cell, folder, episode):
    task = episode['task']
    key = f"X0-{task}.json"
    w = read(folder / 'worlds' / key)
    events = [e for e in read(folder / 'events' / key) if e.get('tool_call')]
    assert w['task'] == task and len(events) == len(w['calls'])
    assert not w['harness_errors'] and not episode['error'] and not episode['hung']
    basket = cell.startswith('K')
    kl = cell.startswith('KL')
    assert kl == ('unit_counts' in w['variants']) == ('several_lines' in w['variants'])
    tasks = task.split('+')
    world = (rb.ReplicaBasket(tasks, variants=w['variants']) if basket else
             rw.ReplicaWorld(task, search='observed', variants=w['variants']))
    wanted = world.unit_counts if kl else [1] * len(tasks)
    goals = [dict(task=t, aisle=rb.aisle_of(t), wanted=n, budget=STORE.tasks[t]['labels']['rules']['budget'])
             for t, n in zip(tasks, wanted)]
    assert len({g['aisle'] for g in goals}) == len(tasks)
    summary = Counter(episodes=1, goals=len(tasks), asked=sum(wanted))
    history, seen, raw_edits = [], set(), set()
    cart = Counter()
    for step, (raw, event) in enumerate(zip(w['calls'], events), 1):
        call = event['tool_call']
        assert raw == {'name': call['name'], 'args': json.loads(call['arguments'])}
        start = len(world.canonical_calls)
        result = world.respond({'step': step, 'action': raw})
        assert {k: result[k] for k in ('step', 'observation', 'finished')} == event['environment_result']
        calls = world.canonical_calls[start:]
        answers = world.canonical_observations[start:]
        assert len(calls) == len(answers)
        if raw['name'] not in EDITS:
            assert all(c['name'] != 'put_quantity' for c in calls)
            continue
        before = cart.copy()
        expected, rows, whole = decode(raw, before)
        assert whole == kl
        facts = Counter(writes=1, whole=int(whole))
        facts['duplicate_id_rows'] = len(rows) - len(dict(rows))
        fingerprint = json.dumps(raw, sort_keys=True)
        facts['repeated_payload'] = int(fingerprint in raw_edits)
        raw_edits.add(fingerprint)
        facts['no_change'] = int(before == expected)
        for c, obs in zip(calls, answers):
            assert c['name'] == 'put_quantity'
            a = c['args']
            pid, count, verb = a['article'], a['count_needed'], a['verb_type']
            assert count > 0
            facts[verb] += 1
            if verb == 'plus':
                if cart[pid] > 0:
                    facts['raised_held'] += 1
                elif pid in seen:
                    facts['readded_removed'] += 1
                seen.add(pid)
                cart[pid] += count
            else:
                assert verb == 'discard' and cart[pid] >= count
                cart[pid] -= count
            assert obs == {'id': pid, 'qty': cart[pid]}
        cart = +cart
        assert cart == expected == Counter({r['id']: r['qty'] for r in world.trolley if r['qty'] > 0})
        parts, extras = assess(cart, goals)
        facts['over_after_write'] = int(any(g['over_units'] for g in parts))
        facts['several_after_write'] = int(any(len(g['lines']) > 1 for g in parts))
        facts['extra_after_write'] = int(bool(extras))
        facts['over_budget_after_write'] = int(any(g['over_cents'] for g in parts))
        summary.update(facts)
        history.append(dict(step=step, raw=raw, before=before, after=cart.copy(),
                            counts=+facts, operations=calls))
    for k in ('orders', 'declines', 'canonical_calls', 'canonical_observations'):
        assert getattr(world, k) == w[k]
    assert len(w['orders']) + len(w['declines']) == 1
    assert w['orders'] == episode['orders'] and w['declines'] == episode['declines']
    assert sum(c['name'] == 'submit_purchase' for c in w['canonical_calls']) == len(w['orders'])
    summary['orders'] = len(w['orders'])
    summary['declines'] = len(w['declines'])
    summary['passed'] = int(episode['verdict']['correct'])
    summary['many_writes'] = int(len(history) > 1)
    for k in ('repeated_payload', 'no_change', 'duplicate_id_rows', 'raised_held', 'readded_removed', 'over_after_write'):
        summary[k + '_episodes'] = int(bool(summary[k]))
    parts, extras = [], {}
    if w['orders']:
        order = w['orders'][0]
        final = {r['id']: r['how_many'] for r in order['lines']}
        assert len(final) == len(order['lines']) and final == cart and order['step'] == len(events)
        assert order['charged'] == sum(product(pid)['price'] * n for pid, n in cart.items())
        parts, extras = assess(cart, goals)
        summary.update(lines=len(cart), bought=sum(cart.values()), extra_lines=sum(map(len, extras.values())),
                       several=sum(len(g['lines']) > 1 for g in parts),
                       missing=sum(not g['lines'] for g in parts),
                       over_units=sum(g['over_units'] for g in parts),
                       over_goals=sum(bool(g['over_units']) for g in parts),
                       under_goals=sum(g['units'] < g['wanted'] for g in parts),
                       over_budget=sum(bool(g['over_cents']) for g in parts),
                       over_cents=sum(g['over_cents'] for g in parts))
        if basket:
            v = w['basket_verdict']
            assert summary['extra_lines'] == v['extra_lines']
            assert summary['several'] == sum(p['category'] == 'several lines' for p in v['parts'])
            assert summary['missing'] == sum(p['category'] == 'missing' for p in v['parts'])
    else:
        summary['declined_nonempty'] = int(bool(cart))
    return dict(cell=cell, task=task, counts=summary, goals=goals, purchased=parts,
                extra_aisles=extras, edits=history, final=w['orders'], verdict=episode['verdict']['category'])


def main():
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    assert sha256((REPO / 'forks/fork_3/agent_v7.py').read_bytes()).hexdigest() == ARTIFACT
    for t in rw.L.GOAL_SPECS:
        for encoded, meta in STORE.tasks[t]['labels']['orders'].items():
            if meta['category'] == 'correct':
                order = json.loads(encoded)
                assert len(order) == 1 and order[0][1] == 1
    records = []
    for cell, n in CELLS.items():
        folder = WAVE / f'{cell}-f3v7-s0'
        info = read(folder / 'summary.json')
        assert info['build'] == BUILD and info['artifacts']['X0'][1] == ARTIFACT
        assert sha256((folder / 'artifacts' / f'X0-{ARTIFACT[:8]}.py').read_bytes()).hexdigest() == ARTIFACT
        assert not info['dry'] and not info['refused_by_limit']
        episodes = [json.loads(x) for x in (folder / 'episodes.jsonl').read_text().splitlines()]
        expected = ({'+'.join(tasks) for tasks in rb.long_baskets(int(cell[-1]))} if cell.startswith('K')
                    else set(rw.L.GOAL_SPECS))
        assert {e['task'] for e in episodes} == expected and len(episodes) == len(expected) == n
        for e in episodes:
            records.append(inspect(cell, folder, e))
    totals = {}
    sets = {**{k: [k] for k in CELLS}, 'singles': list('ABCD'), 'K': ['K2','K3','K4','K5'],
            'KL': ['KL2','KL3'], 'baskets': [c for c in CELLS if c.startswith('K')]}
    for label, cells in sets.items():
        counts = Counter()
        for row in records:
            if row['cell'] in cells:
                counts.update(row['counts'])
        totals[label] = counts
    exceptions = []
    for row in records:
        if any(row['counts'][key] for key in ('extra_lines', 'over_units', 'several', 'over_budget')):
            exceptions.append({k: v for k, v in row.items() if k != 'edits'})
            exceptions[-1]['anomalous_edits'] = [
                e for e in row['edits'] if e['counts']['duplicate_id_rows']
                or e['counts']['over_after_write'] or e['counts']['extra_after_write']]
    print(json.dumps(dict(build=BUILD, artifact=ARTIFACT, totals=totals, exceptions=exceptions),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
