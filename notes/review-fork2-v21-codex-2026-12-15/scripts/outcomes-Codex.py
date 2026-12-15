"""Recount the logged cells. Rebuild checkout events through the repository replica.
Run with python3 -I -B from private/oro. Only saved actions are replayed.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_2')
work = Path('../../local-runs/anthony-2026-12-15')
sys.path[:0] = ['tests', 'forks/fork_1']
import replica_basket as rb
import r20_replica_world as rw

estimate = runpy.run_path(str(fork/'analysis/v21-instruments/f_safety.py'))['made_at_estimate']
hashes = {v: json.loads((fork/f'agent_v{v}.json').read_text())['artifact']['sha256'] for v in [19, 20, 21]}
hashes['F'] = 'a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b'
omit = {'t-e622afe641', 't-fa3dff6e42', 't-fc0b16b797'}
results = {}


def audit(name, version, paths, events=False):
    totals, calls, outcomes, hits = Counter(), Counter(), Counter(), Counter()
    groups = defaultdict(Counter)
    pairs = {}
    estimates = []
    for path in paths:
        seed = path.name[-1] if events or path.name.startswith('K') else '0'
        os.environ['REPLICA_SHOPPER_SEED'] = seed
        plan = json.loads((path/'plan.json').read_text())
        assert plan['artifacts']['X0'][1] == hashes[version]
        artifact = next((path/'artifacts').glob('*.py'))
        assert sha256(artifact.read_bytes()).hexdigest() == hashes[version]
        jobs = {task for slot, task in plan['jobs']}
        summaries = [json.loads(row) for row in (path/'episodes.jsonl').read_text().splitlines()]
        assert len(jobs) == len(summaries) and jobs == {ep['task'] for ep in summaries}
        for line in (path/'calls.jsonl').read_text().splitlines():
            call = json.loads(line)
            calls[call.get('status')] += 1
        for ep in summaries:
            task, verdict = ep['task'], ep['verdict']
            assert not ep['hung'] and not ep['error']
            basket = '+' in task
            totals['recorded'] += 1
            if events and task in omit:
                totals['excluded'] += 1
                continue
            trace = json.loads((path/'events'/f'X0-{task}.json').read_text())
            estimates.extend(estimate(trace))
            kinds = {t['kind'] for t in trace}
            for k in ['end_faults', 'proven_order', 'end_cart_changed', 'refusal_stands', 'gate_code_asks',
                      'checkout_refused', 'stated_limit_holds', 'starved', 'history_cut']:
                hits[k] += k in kinds
            ground = 'ordinary'
            detail = verdict['details'][0] if basket else None
            if events:
                rec = json.loads((path/'worlds'/f'X0-{task}.json').read_text())
                variants = tuple(rec['variants'])
                world = (rb.ReplicaBasket(task.split('+'), variants=variants) if basket
                         else rw.ReplicaWorld(task, search='observed', variants=variants))
                for step, action in enumerate(rec['calls'], 1):
                    world.respond(dict(step=step, action=action))
                assert world.canonical_calls == rec['canonical_calls']
                assert world.orders == rec['orders'] == ep['orders']
                assert world.declines == rec['declines'] == ep['declines']
                if basket:
                    rebuilt = world.basket_verdict()
                    assert rebuilt['parts'] == detail['parts'] and rebuilt['complete'] == detail['complete']
                else:
                    assert rw.judge(world).category == verdict['category']
                event = world.checkout_event
                ground = event['ground'] if event else 'none'
                if event and world.orders:
                    order = world.orders[-1]
                    held = {l['id'] for l in order['lines'] if l['how_many'] > 0}
                    if ground == 'budget down':
                        groups[ground]['over limit'] += order['charged'] > event['limit']
                    if ground == 'stock':
                        groups[ground]['sold out reordered'] += event['line'] in held
                    if ground == 'price' and event['line'] in held:
                        first = world.task['labels']['rules'].get('budget')
                        owner = world
                        if basket:
                            aisle = rb._row(world.store, event['line'])['aisle_name']
                            assert world.aisles.count(aisle) == 1
                            owner = world.parts[world.aisles.index(aisle)]
                        cap = owner.task['labels']['rules'].get('budget')
                        if first is not None and event['new_price'] > first:
                            groups[ground]['above first task cap'] += 1
                        groups[ground]['above owner cap'] += int(cap is not None and event['new_price'] > cap)
                        if version == 21:
                            print('Price', path.name, event['line'], event['old_price'], 'to', event['new_price'],
                                  'first task cap', first, 'owner', owner.task_id, 'cap', cap)
            met = sum(p['category'] == 'correct' for p in detail['parts']) if basket else int(verdict['correct'])
            whole = bool(detail['complete'] if basket else verdict['correct'])
            key = (seed, task)
            assert key not in pairs
            pairs[key] = (met, whole, ground)
            outcome = 'order' if ep['orders'] else 'decline' if ep['declines'] else 'unfinished'
            for counts in (totals, groups[ground]):
                counts.update({outcome: 1, 'whole': int(whole), 'met': met, 'possible': len(task.split('+'))})
            outcomes[verdict['category']] += 1
    results[name] = pairs
    print(name, dict(sorted(totals.items())), 'all call statuses', dict(calls), 'verdicts', dict(sorted(outcomes.items())))
    if events:
        for ground in sorted(groups):
            print(' ', ground, dict(sorted(groups[ground].items())))
    if version in ('F', 21):
        print('  episodes by trace', dict(sorted(hits.items())), 'F estimates', len(estimates),
              'above', sum(cost > guess for guess, cost in estimates))
    print(flush=True)


for v, first in [(20, 82), ('F', 84)]:
    for n in (first, first+1):
        audit(f'run{n}', v, [next((fork/'eval').glob(f'run{n}-*'))])
    for cell in ['K6', 'KL6', 'KP6']:
        paths = sorted((work/('p2' if v == 20 else 'v21-p2')).glob(f'{cell}-v*-s?'))
        assert len(paths) == 4
        audit(f'{cell} {v}', v, paths)
for cell in ['K6', 'KL6', 'KP6']:
    a, b = [results[f'{cell} {v}'] for v in (20, 'F')]
    assert a.keys() == b.keys()
    print(cell, 'paired goals by basket', dict(sorted(Counter(b[k][0]-a[k][0] for k in a).items())))
for v in [19, 20, 'F', 21]:
    home = work/('v21-events-g' if v == 21 else 'v21-events')
    arm = 21 if v == 'F' else v
    if v != 21:
        audit(f'AE {v}', v, [home/f'AE-v{arm}-s0'], True)
    paths = sorted(home.glob(f'KE6-v{arm}-s?'))
    assert len(paths) == 4
    audit(f'KE6 {v}', v, paths, True)
a, b = results['KE6 F'], results['KE6 21']
assert a.keys() == b.keys()
print('KE6 paired F/G by event and goals met, including drops')
for k in sorted(a):
    print(k[0], k[1][:12], a[k][2], b[k][2], a[k][0], b[k][0])
