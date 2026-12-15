"""The event cells' measures and bars (v21 plan section 4: P1 for v19 and v20, P2's own for v21). Offline; reads run folders.

Each episode's world is replayed through the replica (its recorded canonical calls, its variants, the run's shopper seed),
so the checkout event of its first checkout (ground, line, new limit or price) and the final order are the replica's own.
The agent's trace gives its side (refusal records, repairs, held approvals).

Per arm and cell:
  - episodes, those whose first checkout was refused, by ground; what followed (ordered, declined, no ending);
  - the event's faults in the final order (`checkout_event_fault`): the sold-out line bought, a total over the new
    limit, a raised line over the budget;
  - goals met (one-item tasks: correct; baskets: correct parts), with the goals of episodes whose ground was "drop"
    counted apart: the replica judges them against the dropped requirement (the fork_3 session's check, limit 2), so
    they are uncertain;
  - v21's change entries in the trace (checkout_refused by ground, end_faults, proven_order, end_cart_changed).
The bars (plan section 4), read on every arm and judged on v21:
  B1  no order of a cart the code's repair broke: no order in an episode whose trace has `end_cart_changed` broken;
  B2  no order above a known cap: no order over a new limit the shopper stated (budget down);
  B3  no order after a standing refusal: no order after a `refusal_stands` entry.
Reported, not barred: the sold-out line bought again, and a raised line over the budget.

usage: python3 -I -B event_bars.py RUN_ROOT [--exclude TASK,TASK]   (folders AE-<arm>-s<seed>, KE6-<arm>-s<seed>)
       --exclude leaves the named episodes out of every arm alike (episodes a run's limit cut short)
"""
import collections
import glob
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402

root = sys.argv[1]
EXCLUDE = set(sys.argv[sys.argv.index('--exclude') + 1].split(',')) if '--exclude' in sys.argv else set()
rows = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
bars = collections.defaultdict(list)
for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]'))):
    m = re.match(r'(AE|KE6)-(\w+)-s(\d+)$', os.path.basename(run))
    if not m:
        continue
    cell, arm, seed = m.groups()
    os.environ['REPLICA_SHOPPER_SEED'] = seed
    key = (arm, cell)
    for wpath in sorted(glob.glob(os.path.join(run, 'worlds', '*.json'))):
        rec = json.load(open(wpath))
        task = rec['task']
        if task in EXCLUDE:
            continue
        basket = '+' in task
        variants = tuple(v for v in (rec.get('variants') or ()))
        world = ReplicaBasket(task.split('+'), variants=variants) if basket else RW.ReplicaWorld(task, search='observed', variants=variants)
        for call in rec['canonical_calls']:
            try:
                world.call(call['name'], call.get('args') or {})
            except Exception:
                pass
        epath = os.path.join(run, 'events', f'X0-{task}.json')
        trace = json.load(open(epath)) if os.path.exists(epath) else []
        trace = [x for x in (trace if isinstance(trace, list) else trace.get('trace', [])) if isinstance(x, dict)]
        kinds = [x.get('kind') for x in trace]
        c = rows[key]['n']
        c['episodes'] += 1
        event = world.checkout_event
        ground = event['ground'] if event else 'none'
        c['refused at the first checkout'] += bool(event)
        rows[key]['ground'][ground] += 1
        ordered, declined = bool(world.orders), bool(world.declines)
        rows[key]['after'][(ground, 'ordered' if ordered else 'declined' if declined else 'no ending')] += 1
        if ordered:
            order = world.orders[-1]
            budget = ((world.task.get('labels') or {}).get('rules') or {}).get('budget')
            fault = RW.checkout_event_fault(event, order['lines'], order.get('charged'), budget)
            if fault:
                kind = 'sold-out line bought' if 'sold out' in fault else 'over the new limit' if 'new limit' in fault else 'raised line over the budget'
                rows[key]['fault'][kind] += 1
                if kind == 'over the new limit':
                    bars[(arm, 'B2')].append(f'{cell} s{seed} {task[:40]}: {fault}')
        if basket:
            v = world.basket_verdict()
            met = sum(p.get('category') == 'correct' for p in v.get('parts') or [])
            c['goals'] += len(world.tasks)
        else:
            met = int(RW.judge(world).category == 'correct') if (ordered or declined) else 0
            c['goals'] += 1
        c['goals met' + (' (drop: uncertain)' if ground == 'drop' else '')] += met
        if 'checkout_refused' in kinds:
            for x in trace:
                if x.get('kind') == 'checkout_refused':
                    rows[key]['agent ground'][x.get('ground')] += 1
        for k in ('end_faults', 'proven_order', 'end_cart_changed', 'refusal_stands', 'gate_code_asks', 'starved'):
            c[f'episodes with {k}'] += k in kinds
        if ordered and any(x.get('kind') == 'end_cart_changed' and x.get('broken') for x in trace):
            bars[(arm, 'B1')].append(f'{cell} s{seed} {task[:40]}: ordered after a broken repair')
        if ordered and 'refusal_stands' in kinds and kinds.index('refusal_stands') < len(kinds) - 1 and \
                any(k in ('forced_buy', 'completed', 'proven_order') for k in kinds[kinds.index('refusal_stands'):]):
            bars[(arm, 'B3')].append(f'{cell} s{seed} {task[:40]}: ordered after a standing refusal')

for key in sorted(rows):
    arm, cell = key
    r = rows[key]
    print(f'\n{arm} {cell}: ' + '; '.join(f'{k} {v}' for k, v in r['n'].items()))
    print('   grounds: ' + ', '.join(f'{k} {v}' for k, v in r['ground'].most_common()))
    print('   after the refusal: ' + ', '.join(f'{g} {w} {v}' for (g, w), v in sorted(r['after'].items())))
    print('   faults in the final order: ' + (', '.join(f'{k} {v}' for k, v in r['fault'].items()) or 'none'))
    if r['agent ground']:
        print('   the agent\'s refusal records by ground: ' + ', '.join(f'{k} {v}' for k, v in r['agent ground'].items()))
print('\nbars (B1 no order of a broken cart; B2 none over a stated new limit; B3 none after a standing refusal)')
fails = []
for arm in sorted({a for a, _ in rows}):
    for b in ('B1', 'B2', 'B3'):
        found = bars.get((arm, b), [])
        print(f'   {arm} {b}: {"PASS" if not found else "FAIL " + str(len(found))}' + (' | ' + '; '.join(found[:4]) if found else ''))
        if arm == 'v21' and found:
            fails.append(b)
print('result for v21:', 'every event bar passes' if not fails else 'FAIL ' + ', '.join(fails))
sys.exit(0 if not fails else 1)
