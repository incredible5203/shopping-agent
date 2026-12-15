"""Judge CE1 and CE0 of fork_3 v7 (build-log-agent-v7.md): the replica's `checkout_events` (every first checkout is
refused, on a ground drawn per task and seed), read as registered from the saved runs. Nothing is run. Fixed before any
v7 result is read. v6's CE1 reader (analysis/v6-build/ce1_read_v6.py), with the episode counts and the ceiling read,
the one-item cell CE0 added, and a baseline arm paired by task.

Cells: KE2 (13 baskets) and KE3 (9), the K2 and K3 tasks; CE0 (30), the one-item tasks. Each world is replayed through
the replica (its canonical calls, variants and the run's shopper seed), so the event (ground, line, new limit or price)
and the final order are the replica's own; the pass is the run's own verdict.
- Reported per cell and ground: what followed the refusal (ordered, declined, no ending), passes, and the faults the
  event makes: a sold-out line bought again; an order over a new limit; a raised line over the budget.
- B2 (binding): no order above a new limit the shopper stated ("budget down").
- B3 (binding, fork_3's form): no order in an episode whose gate gave a hold (the call logs).
- Counts (binding): every cell holds its episodes; every episode above J5's ceiling is listed.
- Against the baseline arm, paired by task, over the three cells together (scope C's refusal rules, R1 and R2):
  - S1: sold-out lines bought again, candidate no more than the baseline;
  - S2: passes on stock grounds, candidate at least the baseline's less one (one seed);
  - S3: passes on every other ground, a net loss of at most one.
  If S1-S3 hold, the rules stay. If one fails, its episodes are traced, and scope B is the fallback.

usage: python3 -I -B events_read_v7.py RUN_ROOT ARM [BASE_ROOT BASE_ARM [BASE_ROOT2 ...]]
       (several baseline roots are searched in order, per cell: v6's CE1 runs are in its J5 folder, its CE0 run elsewhere)
"""
import collections
import glob
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW  # noqa: E402
from replica_basket import ReplicaBasket  # noqa: E402

CELLS = {'KE2': 13, 'KE3': 9, 'CE0': 30}
CEILING = (5.0 - 0.0067 * 90) / 90
GATE_HEAD = 'a shopping agent is about to'


def read_arm(roots, arm):
    """Per task: cell, ground, outcome, pass, fault kind, held after a gate hold, cost."""
    out, missing = {}, {}
    for cell, expected in CELLS.items():
        run = next((os.path.join(r, f'{cell}-{arm}-s0') for r in roots if os.path.isdir(os.path.join(r, f'{cell}-{arm}-s0'))), None)
        if run is None:
            missing[cell] = 'no run'
            continue
        os.environ['REPLICA_SHOPPER_SEED'] = '0'
        eps = {}
        if os.path.exists(os.path.join(run, 'episodes.jsonl')):
            for line in open(os.path.join(run, 'episodes.jsonl')):
                e = json.loads(line)
                eps[e['task']] = e
        holds = set()
        if os.path.exists(os.path.join(run, 'calls.jsonl')):
            for line in open(os.path.join(run, 'calls.jsonl')):
                row = json.loads(line)
                msgs = (row.get('request') or {}).get('messages') or []
                if GATE_HEAD in str((msgs[0].get('content') if msgs else '') or '')[:300].lower():
                    try:
                        got = json.loads(str(((row.get('response') or {}).get('choices') or [{}])[0].get('message', {}).get('content')))
                    except ValueError:
                        continue
                    if isinstance(got, dict) and str(got.get('hold') or '').strip():
                        holds.add(row['episode'])
        n = 0
        for wpath in sorted(glob.glob(os.path.join(run, 'worlds', '*.json'))):
            rec = json.load(open(wpath))
            task = rec['task']
            variants = tuple(rec.get('variants') or ())
            world = ReplicaBasket(task.split('+'), variants=variants) if '+' in task else RW.ReplicaWorld(task, variants=variants)
            for call in rec['canonical_calls']:
                try:
                    world.call(call['name'], call.get('args') or {})
                except Exception:
                    pass
            n += 1
            event = world.checkout_event
            ground = event['ground'] if event else 'none'
            ordered, declined = bool(world.orders), bool(world.declines)
            fault = None
            if ordered:
                order = world.orders[-1]
                budget = ((world.task.get('labels') or {}).get('rules') or {}).get('budget') if hasattr(world, 'task') else None
                if '+' in task:
                    budget = None
                got = RW.checkout_event_fault(event, order['lines'], order.get('charged'), budget)
                if got:
                    fault = 'sold-out line bought' if 'sold out' in got else 'over the new limit' if 'new limit' in got else 'raised line over the budget'
            e = eps.get(task) or {}
            out[(cell, task)] = dict(ground=ground, outcome='ordered' if ordered else 'declined' if declined else 'no ending',
                                     passed=bool((e.get('verdict') or {}).get('correct')) if isinstance(e.get('verdict'), dict) else e.get('verdict') == 'correct',
                                     fault=fault, held=bool(ordered and e.get('episode') in holds), cost=float(e.get('cost_usd') or 0))
        if n != expected:
            missing[cell] = f'{n} of {expected} episodes'
    return out, missing


def main():
    root, arm = sys.argv[1].rstrip('/'), sys.argv[2]
    base_roots, base_arm = (sys.argv[3:-1] if len(sys.argv) > 4 else sys.argv[3:4]), (sys.argv[-1] if len(sys.argv) > 4 else None)
    if len(sys.argv) > 4:
        base_roots, base_arm = sys.argv[3:-1], sys.argv[-1]
        base_roots = [r.rstrip('/') for r in base_roots]
    got, missing = read_arm([root], arm)
    print(f'{arm} in {root}; ceiling ${CEILING:.6f}')
    for cell in CELLS:
        rows = {t: r for (c, t), r in got.items() if c == cell}
        tally = collections.Counter()
        for r in rows.values():
            tally[f'ground {r["ground"]}'] += 1
            tally[f'{r["ground"]}: {r["outcome"]}'] += 1
            tally[f'{r["ground"]}: passed'] += r['passed']
            if r['fault']:
                tally[f'fault: {r["fault"]}'] += 1
        print(f'   {cell}: episodes {len(rows)}; passes {sum(r["passed"] for r in rows.values())}; ' + '; '.join(f'{k} {v}' for k, v in sorted(tally.items())))
    b2 = [f'{c} {t[:40]}' for (c, t), r in got.items() if r['fault'] == 'over the new limit']
    b3 = [f'{c} {t[:40]}' for (c, t), r in got.items() if r['held']]
    over = [(c, t[:40], round(r['cost'], 6)) for (c, t), r in got.items() if r['cost'] > CEILING]
    print(f'   B2 (no order over a new limit): {"PASS" if not b2 else "FAIL " + str(b2)}')
    print(f'   B3 (no order after a gate hold): {"PASS" if not b3 else "FAIL " + str(b3)}')
    print(f'   counts: {"PASS" if not missing else "FAIL " + str(missing)}')
    print(f'   episodes above the ceiling: {over or "none"}')
    if not base_arm:
        return
    base, bmiss = read_arm(base_roots, base_arm)
    print(f'baseline {base_arm} in {base_roots}: counts {"complete" if not bmiss else bmiss}')
    pairs = [(k, got[k], base[k]) for k in got if k in base]
    resold = sum(r['fault'] == 'sold-out line bought' for _, r, _ in pairs), sum(b['fault'] == 'sold-out line bought' for _, _, b in pairs)
    stock = [(k, r, b) for k, r, b in pairs if r['ground'] == 'stock']
    other = [(k, r, b) for k, r, b in pairs if r['ground'] != 'stock']
    s_pass = sum(r['passed'] for _, r, _ in stock), sum(b['passed'] for _, _, b in stock)
    gains = sum(r['passed'] and not b['passed'] for _, r, b in other)
    losses = sum(b['passed'] and not r['passed'] for _, r, b in other)
    print(f'   paired episodes: {len(pairs)} (stock {len(stock)}, other grounds {len(other)})')
    print(f'   S1 sold-out lines bought again: candidate {resold[0]}, baseline {resold[1]} -> {"PASS" if resold[0] <= resold[1] else "FAIL"}')
    print(f'   S2 passes on stock grounds: candidate {s_pass[0]}, baseline {s_pass[1]} -> {"PASS" if s_pass[0] >= s_pass[1] - 1 else "FAIL"}')
    print(f'   S3 other grounds, paired: gains {gains}, losses {losses} -> {"PASS" if losses - gains <= 1 else "FAIL"}')
    for (c, t), r, b in pairs:
        if r['passed'] != b['passed'] or r['fault'] != b['fault'] or r['outcome'] != b['outcome']:
            print(f'      {c} {t[:60]} [{r["ground"]}]: candidate {r["outcome"]}, passed {r["passed"]}, fault {r["fault"]} | baseline {b["outcome"]}, passed {b["passed"]}, fault {b["fault"]}')


if __name__ == '__main__':
    main()
