"""The cart-judgment prototypes (arms/build_j.py) on the tasks named: passes, judge calls and what the rule did.

Reads run folders CELL-ARM-sSEED under the root given, whole episodes only (no call refused for the key's limit).
Per arm: passes by task and by cell; cart judgments on the heavy and the light model; heavy calls the guard
refused; carts kept without a second review (trace kind named_cart_kept); mean and largest cost; episodes above the
team's ceiling. Then each arm against the first arm named, paired on cell, seed and task.

usage: python3 -I -B j_report.py RUN_ROOT REF ARM [ARM ...] [--tasks TASK,TASK]
"""
import collections
import glob
import json
import math
import os
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]
only = None
if '--tasks' in args:
    i = args.index('--tasks')
    only = set(args[i + 1].split(','))
    del args[i:i + 2]
root, arms = args[0].rstrip('/'), args[1:]
CEILING = 0.0377
rows = {}
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/calls.jsonl') or not os.path.exists(run + '/episodes.jsonl'):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if arm not in arms:
        continue
    refused = {json.loads(l).get('episode') for l in open(run + '/calls.jsonl') if json.loads(l).get('status') in (402, 403)}
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        task = ep['task']
        if ep['episode'] in refused or not (ep.get('cost_usd') or 0) or '+' in task or (only and task not in only):
            continue
        trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
        calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
        heavy = sum(1 for c in calls if str(c.get('call')).startswith('check') and 'sonnet' in str(c.get('model')))
        light = sum(1 for c in calls if str(c.get('call')).startswith('check') and 'sonnet' not in str(c.get('model')))
        checks = [e for e in trace if e.get('kind') == 'check']
        rows[(cell, arm, seed, task)] = dict(correct=bool(ep['verdict'].get('correct')), category=ep['verdict'].get('category'), cost=ep.get('cost_usd') or 0.0, heavy=heavy, light=light,
                                             skips=sum(1 for e in trace if e.get('kind') == 'spend_skip'), kept=sum(1 for e in trace if e.get('kind') == 'named_cart_kept'),
                                             not_ok=sum(1 for e in checks if (e.get('got') or {}).get('ok') is False), steps=len(ep.get('world_calls') or []))
tasks = sorted({k[3] for k in rows})
cells = sorted({k[0] for k in rows})
print(f'whole one-item episodes read: ' + ', '.join(f'{a} {sum(1 for k in rows if k[1] == a)}' for a in arms) + f'; tasks {len(tasks)}; cells {cells}')
print('\narm     episodes   passed          ' + ''.join(f'{t:>16s}' for t in tasks[:6]) + '   ' + ''.join(f'{c:>8s}' for c in cells))
for a in arms:
    rs = {k: r for k, r in rows.items() if k[1] == a}
    if not rs:
        continue
    n = len(rs)
    by_task = ''.join(f"{sum(r['correct'] for k, r in rs.items() if k[3] == t):9d} of {sum(1 for k in rs if k[3] == t):3d}" for t in tasks[:6])
    by_cell = ''.join(f"{sum(r['correct'] for k, r in rs.items() if k[0] == c):5d}/{sum(1 for k in rs if k[0] == c):<3d}" for c in cells)
    print(f"{a:7s} {n:6d}   {sum(r['correct'] for r in rs.values()):4d} ({sum(r['correct'] for r in rs.values()) / n:5.1%})   {by_task}   {by_cell}")
print('\narm     heavy judgments   light judgments   episodes with a refused heavy call   reviews that said "not right"   carts kept without a second review   cost mean   largest   above the ceiling   steps mean')
for a in arms:
    rs = [r for k, r in rows.items() if k[1] == a]
    if not rs:
        continue
    n = len(rs)
    print(f"{a:7s} {sum(r['heavy'] for r in rs):10d}        {sum(r['light'] for r in rs):10d}        {sum(1 for r in rs if r['skips']):14d}                     {sum(r['not_ok'] for r in rs):10d}                      "
          f"{sum(r['kept'] for r in rs):10d}                  {sum(r['cost'] for r in rs) / n:.4f}    {max(r['cost'] for r in rs):.4f}    {sum(1 for r in rs if r['cost'] > CEILING):6d}          {sum(r['steps'] for r in rs) / n:5.1f}")
ref = arms[0]
print(f'\neach arm against {ref}, paired on cell, seed and task')
for a in arms[1:]:
    pairs = [(rows[k], rows[(k[0], ref, k[2], k[3])]) for k in rows if k[1] == a and (k[0], ref, k[2], k[3]) in rows]
    if not pairs:
        continue
    w = sum(1 for x, y in pairs if x['correct'] and not y['correct'])
    l = sum(1 for x, y in pairs if y['correct'] and not x['correct'])
    z = (w - l) / math.sqrt(w + l) if w + l else 0.0
    print(f"   {a:6s}: pairs {len(pairs):4d}; passed {sum(x['correct'] for x, _ in pairs)} against {sum(y['correct'] for _, y in pairs)}; {a} only {w}, {ref} only {l}; net {w - l:+d}; z = {z:+.2f}")
