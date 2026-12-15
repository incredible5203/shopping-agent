"""Paired counts, checkout decisions and selection traces from local saved calls.
Run in private/oro. Replica replay uses the original actions and step numbers.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

sys.path[:0] = ['tests', 'forks/fork_1']
import r20_replica_world as rw
import replica_basket as rb

root = Path('../../local-runs/anthony-2026-12-15')
fork = Path('forks/fork_3')
os.environ['REPLICA_SHOPPER_SEED'] = '0'
store = rw.Store.get()
dress = 't-4818b794cc'
products = ['p-4870309abef3', 'p-b48b1a5477d6']
for pid in products:
    row = rb._row(store, pid)
    print(pid, row['name'][:75], row['price'])
print('dress hidden requirements', store.tasks[dress]['hidden_needs'])
totals, pairs = defaultdict(Counter), defaultdict(dict)
for v, folder in [(5, 'f3v5'), (6, 'f3v6-j5')]:
    source = fork / f'agent_v{v}.py'
    digest = sha256(source.read_bytes()).hexdigest()
    for cell in ['A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'] + (['KE2', 'KE3'] if v == 6 else []):
        d = root / folder / f'{cell}-f3v{v}-s0'
        plan = json.loads((d/'plan.json').read_text())
        assert plan['artifacts']['X0'][1] == digest == sha256(next((d/'artifacts').glob('*.py')).read_bytes()).hexdigest()
        records = list(map(json.loads, (d/'episodes.jsonl').read_text().splitlines()))
        assert len(records) == len(set(r['task'] for r in records)) == len(plan['jobs'])
        assert set(r['task'] for r in records) == {job[1] for job in plan['jobs']}
        basket = cell.startswith('K')
        events = cell.startswith('KE')
        group = cell if events else 'single' if not basket else 'K2-K3' if cell in ('K2','K3') else 'K4-K5'
        c = totals[v, group]
        calls = defaultdict(list)
        for row in map(json.loads, (d/'calls.jsonl').read_text().splitlines()):
            calls[row['episode']].append(row)
        for e in records:
            assert not e['error'] and not e['hung'] and e['wall_seconds'] < 300
            t = e['task']
            verdict = e['verdict']
            rows = calls[e['episode']]
            assert len(rows) == e['inference_calls']
            c['episodes'] += 1
            c['calls'] += len(rows)
            c['unjudged'] += verdict['category'] == 'unjudged'
            c['decline'] += bool(e['declines'])
            ok = verdict['details'][0]['complete'] if basket else verdict['correct']
            c['complete'] += int(ok)
            pairs[v][cell, t] = bool(ok)
            if not basket:
                continue
            parts = verdict['details'][0]['parts']
            c['possible'] += len(t.split('+'))
            c['correct parts'] += sum(p['category'] == 'correct' for p in parts)
            w = json.loads((d/'worlds'/f'X0-{t}.json').read_text())
            if events:
                world = rb.ReplicaBasket(t.split('+'), variants=tuple(w['variants']))
                for step, action in enumerate(w['calls'], 1):
                    world.respond(dict(step=step, action=action))
                assert world.canonical_calls == w['canonical_calls']
                assert world.orders == w['orders'] == e['orders'] and world.declines == w['declines'] == e['declines']
                assert world.basket_verdict()['parts'] == parts
                event = world.checkout_event
                ground = event['ground'] if event else 'none'
                c['event '+ground] += 1
                if ground == 'budget down':
                    print(cell, 'lower cap', event['limit'], 'orders', len(world.orders), 'declined', bool(world.declines))
                if world.orders and ground in ('stock', 'price'):
                    line = event['line']
                    ordered = {l['id'] for l in world.orders[-1]['lines'] if l['how_many'] > 0}
                    if ground == 'stock':
                        c['stock repurchased'] += line in ordered
                    elif line in ordered:
                        aisle = rb._row(store, line)['aisle_name']
                        assert world.aisles.count(aisle) == 1
                        budget = world.parts[world.aisles.index(aisle)].task['labels']['rules'].get('budget')
                        c['price over own cap'] += budget is not None and event['new_price'] > budget
            if group != 'K4-K5':
                continue
            for r in rows:
                heavy = 'sonnet' in r['model']
                c['heavy calls'] += int(heavy)
                c['heavy cost'] += r['cost']*heavy
                c['total cost'] += r['cost']
            if dress in t or (cell == 'K4' and t.startswith('t-9bcd8e8a37')):
                target = dress if dress in t else 't-a9bf915ffc'
                candidates = products if target == dress else ['p-6a8a72d6e843', 'p-eb4d46dfb609']
                print(v, cell, target, 'misses', [(p['task'], p['category']) for p in parts if p['category'] != 'correct'],
                      'routed question', [q for q, goal in zip(w['messages'], w['routed']) if goal == target])
                print(' ordered', [l['id'] for l in e['orders'][0]['lines'] if l['id'] in candidates])
                for i, row in enumerate(rows, 1):
                    req = row['request']
                    msg = row['response']['choices'][0]['message']
                    writes = [(a['function']['name'], pid) for a in msg.get('tool_calls') or []
                              for pid in candidates if pid in a['function']['arguments']]
                    if writes or 'You are the last check before' in str(req['messages'][0]['content'])[:150]:
                        present = [pid for pid in candidates if pid in str(req)]
                        print(' call', i, row['model'], 'visible IDs', present, 'actions', writes,
                              'judgment', str(msg.get('content') or '')[:60] or None)
                        if v == 6 and target != dress and not writes:
                            content = req['messages'][-1]['content']
                            text = content if isinstance(content, str) else ''.join(c['text'] for c in content)
                            line = next(s for s in text.splitlines() if s.startswith('p-eb4d46dfb609:'))
                            info = json.loads(line.split(': ', 1)[1])['details']
                            print(' hoodie facts', {k: info.get(k) for k in ['size','sizes','sleeve length']})

for key, data in totals.items():
    print(key, dict(sorted((k, round(n, 6)) for k, n in data.items())))
for name, cells in [('one', 'A B C D'), ('short', 'K2 K3'), ('long', 'K4 K5'), ('joint', 'A B C D K2 K3 K4 K5')]:
    keys = [k for k in pairs[5] if k[0] in cells.split()]
    changes = Counter(int(pairs[6][k]) - int(pairs[5][k]) for k in keys)
    print(name, 'paired', len(keys), 'wins', changes[1], 'losses', changes[-1], 'same', changes[0])
