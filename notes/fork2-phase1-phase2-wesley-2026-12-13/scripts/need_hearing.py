"""Hearing by held-back need, per arm: heard, planned early, asked by a name the shopper answers to.

Reads run folders CELL-ARM-sSEED (cells A to D) under the root given, whole episodes only (no model call refused,
some spend). Per held-back need of the replica and per arm: in how many episodes a reply revealed it; in how many
the first plan had its key among the first two picks; in how many a question named it by a name the replica's
shopper answers to. Then the passes on the tasks with a need, and the needs heard by cell.

usage: python3 -I -B need_hearing.py RUN_ROOT ARM [ARM ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
STORE = RW.Store.get()
names = lambda label, need: RW.SubjectShopper._names(label, need) != 'none'
heard, top2, asked = (collections.defaultdict(collections.Counter) for _ in range(3))
by_cell = collections.Counter()
passed, episodes = collections.Counter(), collections.Counter()
for arm in arms:
    for run in sorted(glob.glob(f'{root}/[A-D]-{arm}-s[0-9]')):
        if not os.path.exists(run + '/episodes.jsonl'):
            continue
        refused = {json.loads(l).get('episode') for l in open(run + '/calls.jsonl') if json.loads(l).get('status') in (402, 403)}
        cell = os.path.basename(run)[0]
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            task = ep['task']
            needs = STORE.tasks[task].get('hidden_needs') or []
            if not needs or ep['episode'] in refused or not (ep.get('cost_usd') or 0):
                continue
            w = json.load(open(f"{run}/worlds/{ep['slot']}-{task}.json"))
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
            plan = next((e for e in trace if e.get('kind') == 'plan'), None) or {}
            picks = [str(p.get('label') or '') for p in plan.get('ask') or [] if isinstance(p, dict)]
            episodes[arm] += 1
            passed[arm] += bool(ep['verdict'].get('correct'))
            for need in needs:
                key = (task, need['field'])
                texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
                value = str(need.get('value') or '').lower()
                heard[key][arm] += any(x in texts or (value and value in str(x).lower()) for x in w.get('replies') or [])
                top2[key][arm] += any(names(l, need) for l in picks[:2])
                asked[key][arm] += any(any(names(p, need) for p in RW.listed_properties(q)) for q in w.get('messages') or [])
                heard[key][arm, 'n'] += 1
                by_cell[arm, cell, 'needs'] += 1
                by_cell[arm, cell, 'heard'] += any(x in texts or (value and value in str(x).lower()) for x in w.get('replies') or [])
print('per need and arm: episodes that heard it (its key in the first two picks of the first plan / asked by a name the shopper answers to)')
print(f"{'task':14s} {'need':24s} {'episodes':>8s} " + ' '.join(f'{a:>15s}' for a in arms))
for key in sorted(heard):
    print(f"{key[0]:14s} {key[1]:24s} {heard[key][arms[0], 'n']:8d} " + ' '.join(f"{heard[key][a]:5d} ({top2[key][a]:2d}/{asked[key][a]:2d}) " for a in arms))
tot = lambda table, a: sum(table[key][a] for key in heard)
print(f"{'all needs':14s} {'':24s} {sum(heard[key][arms[0], 'n'] for key in heard):8d} " + ' '.join(f"{tot(heard, a):5d} ({tot(top2, a):2d}/{tot(asked, a):3d})" for a in arms))
print('episodes passed on the tasks with a held-back need: ' + ', '.join(f'{a} {passed[a]} of {episodes[a]}' for a in arms))
print('needs heard by cell:')
for a in arms:
    print(f'   {a:8s} ' + '   '.join(f"{cell}: {by_cell[a, cell, 'heard']:3d} of {by_cell[a, cell, 'needs']:3d} ({by_cell[a, cell, 'heard'] / by_cell[a, cell, 'needs']:4.0%})" for cell in 'ABCD' if by_cell[a, cell, 'needs']))
