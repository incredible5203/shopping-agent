"""Where the planner put a held-back need, and where the lane put it: replica episodes, by arm and kind of cell.

For finding F4 of the v18 review (f4-root-cause.md). The trace's plan event holds the planner's picks in its own
order (item, label, hint) and each item's lane as the code ordered it (its first eight names). For every held-back
need of every episode with a plan: the need's rank among the planner's picks for its item, whether that pick came
with a hint, and its rank in the lane. The item of a basket's part is found by the lane that holds the need's name;
when no lane holds it the need counts as not ranked. Also: which item the first message went to (the lane order),
and whether that item holds a need. Part 4 splits the baskets by the model that made the plan (the heavy model's
call is in the episode's model rows or not): the need first in its lane, and the need heard.

usage: python3 -I -B plan_rank.py [--arms A,B] ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

args = sys.argv[1:]
arms = []
if '--arms' in args:
    i = args.index('--arms')
    arms = args[i + 1].split(',')
    del args[i:i + 2]
STORE = RW.Store.get()
names = lambda name, need: RW.SubjectShopper._names(name, need) != 'none'
rank_of = lambda k: 'first' if k == 0 else 'second' if k == 1 else 'third' if k == 2 else 'fourth or later' if k is not None else 'not ranked'
ORDER = ['first', 'second', 'third', 'fourth or later', 'not ranked']
plan_rank, lane_rank, hint, moved, firsts = (collections.defaultdict(collections.Counter) for _ in range(5))
code = collections.Counter()
by_model = collections.defaultdict(collections.Counter)


def revealed(need, replies):
    texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
    value = str(need.get('value') or '').lower()
    return any(r in texts or (value and value in str(r).lower()) for r in replies)
seen = set()
for root in args:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        if arms and arm not in arms:
            continue
        kind = 'baskets' if cell.startswith('K') else 'one item'
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            path = f"{run}/events/{ep['slot']}-{ep['task']}.json"
            if not os.path.exists(path):
                continue
            trace = [e for e in json.load(open(path)) if isinstance(e, dict)]
            plan = next((e for e in trace if e.get('kind') == 'plan'), None)
            if not plan:
                continue
            picks = [p for p in plan.get('ask') or [] if isinstance(p, dict)]
            lanes = {int(n): v for n, v in (plan.get('lanes') or {}).items()}
            parts = ep['task'].split('+')
            key = (kind, arm)
            holders = set()
            rows = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            model = 'heavy' if any(c.get('call') == 'plan' and 'sonnet' in str(c.get('model')) for c in rows) else 'light'
            wpath = f"{run}/worlds/{ep['slot']}-{ep['task']}.json"
            replies = (json.load(open(wpath)).get('replies') or []) if os.path.exists(wpath) else []
            for t in parts:
                for need in STORE.tasks[t].get('hidden_needs') or []:
                    item = next((n for n, lane in lanes.items() if any(names(x, need) for x in lane)), None)
                    if item is None:
                        item = next((int(p.get('item') or 1) for p in picks if names(str(p.get('label') or ''), need)), None)
                    mine = [p for p in picks if item is not None and int(p.get('item') or 1) == item]
                    at = next((k for k, p in enumerate(mine) if names(str(p.get('label') or ''), need)), None)
                    lat = next((k for k, x in enumerate(lanes.get(item) or []) if names(x, need)), None) if item is not None else None
                    plan_rank[key][rank_of(at)] += 1
                    if len(parts) > 1:
                        b = by_model[cell, arm, model]
                        b['needs'] += 1
                        b['first'] += lat == 0
                        b['heard'] += revealed(need, replies)
                    lane_rank[key][rank_of(lat)] += 1
                    hint[key]['needs'] += 1
                    hint[key]['picked with a hint'] += at is not None and bool(str(mine[at].get('hint') or '').strip())
                    hint[key]['picked first with a hint'] += at == 0 and bool(str(mine[at].get('hint') or '').strip())
                    moved[key]['%s by the planner, %s in the lane' % (rank_of(at), rank_of(lat))] += 1
                    if item is not None and lanes.get(item):
                        code['needs with a lane'] += 1
                        code['the planner had it in its first three'] += at is not None and at <= 2
                        code['   and the lane has it in the same place'] += at is not None and at <= 2 and lat == at
                        code['   and the lane has it out of the first three'] += at is not None and at <= 2 and (lat is None or lat > 2)
                        code['the planner had it later or not at all'] += at is None or at > 2
                        code['   and the code brought it into the first three'] += (at is None or at > 2) and lat is not None and lat <= 2
                    if item is not None:
                        holders.add(item)
            asks = [e for e in trace if e.get('kind') == 'ask']
            if asks and len(parts) > 1 and any(STORE.tasks[t].get('hidden_needs') for t in parts):
                first_item = next((n for n, lane in lanes.items() if lane and any(w in asks[0].get('q', '').lower() for w in [' ' + str(lane[0]).lower() + ' '])), None)
                f = firsts[key]
                f['baskets with a need and a question'] += 1
                f['the first question leads with the first name of a lane whose item holds a need'] += first_item in holders
                f['items'] += len(parts)
                f['items holding a need (found in a lane)'] += len(holders)
                f['items with a hinted pick'] += len({int(p.get('item') or 1) for p in picks if str(p.get('hint') or '').strip()})
keys = sorted(plan_rank)
print("1. the need's rank among the planner's picks for its item, and in the lane the code made of them")
for key in keys:
    n = hint[key]['needs']
    print(f"   {key[0]:8s} {key[1]:7s} needs {n:4d}; by the planner: " + ', '.join(f"{r} {plan_rank[key][r] / n:.0%}" for r in ORDER) + f"; with a hint {hint[key]['picked with a hint'] / n:.0%}, first with a hint {hint[key]['picked first with a hint'] / n:.0%}")
    print(f"   {'':8s} {'':7s} {'':10s} in the lane:    " + ', '.join(f"{r} {lane_rank[key][r] / n:.0%}" for r in ORDER))
print('\n2. where the code moved it (cases of 3 or more)')
for key in keys:
    print(f"   {key[0]:8s} {key[1]:7s} " + '; '.join(f"{k}: {v}" for k, v in moved[key].most_common() if v >= 3 and k.split(' by the planner, ')[0] != k.split(' by the planner, ')[1].replace(' in the lane', '')))
print('   every arm together: ' + '; '.join(f'{k.strip()} {v}' for k, v in code.items()))
print('\n3. baskets with a need: the items and their hints')
order4 = sorted(by_model)
for key in keys:
    f = firsts[key]
    n = f['baskets with a need and a question']
    if n:
        print(f"   {key[1]:7s} baskets {n}; items {f['items'] / n:.2f} a basket, holding a need {f['items holding a need (found in a lane)'] / n:.2f}, with a hinted pick {f['items with a hinted pick'] / n:.2f}")
print('\n4. baskets by the model that made the plan')
for key in order4:
    b = by_model[key]
    print(f"   {key[0]:3s} {key[1]:7s} plan on the {key[2]:5s} model: needs {b['needs']:3d}, first in its lane {b['first']:3d} ({b['first'] / b['needs']:.0%}), heard {b['heard']:3d} ({b['heard'] / b['needs']:.0%})")
