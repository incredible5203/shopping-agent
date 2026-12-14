"""Facts about a build read from recorded paid runs, for the v18 review: how a heavy cart review is told from a
light one, what happens when the guard refuses the loop's call, the first reading of one request, the build's new
trace events, and passes by task.

Reads run folders CELL-ARM-sSEED (made by run_cell.sh). Each run is read once, whichever root names it.

  1. Cart judgments (runs of consecutive calls of kind check or check.judges in an episode's model rows): was the
     last call that answered the heavy model's (the build's rule), was at least $0.004 paid (the prototype's rule),
     was the last call whose reply could be READ the heavy model's (the rule's intent). Rows the agent marked
     unread, and rows with a status (failed calls), are counted.
  2. Episodes in which the guard refused a call of the light model: how many, whether the pass by code ran
     (trace kind code_pass), whether the task was then declined for a short cart (forced_refuse) or ordered.
  3. With --basket PREFIX: the first reading of that basket's request: runs, readings that gave the whole order a
     budget (a recheck follows them), readings kept, goals met when kept.
  4. With --events: episodes that carry each trace kind named.
  5. With --tasks ARM,ARM,...: passes of each one-item task by arm (cells A to D pooled), sorted by the last arm
     less the first.

usage: python3 -I -B run_facts.py [--basket PREFIX] [--events KIND,KIND] [--tasks ARM,ARM] ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]


def take(flag):
    if flag in args:
        i = args.index(flag)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return ''


basket, events, task_arms = take('--basket'), [k for k in take('--events').split(',') if k], [a for a in take('--tasks').split(',') if a]
HEAVY = 'sonnet'
seen, runs = set(), []
for root in args:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        runs.append((cell, arm, seed, run))
judged, rows_of, stops, first, had, passed = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
arms = sorted({r[1] for r in runs})
for cell, arm, seed, run in runs:
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        path = f"{run}/events/{ep['slot']}-{ep['task']}.json"
        if not os.path.exists(path):
            continue
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)]
        kinds = collections.Counter(e.get('kind') for e in trace)
        calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
        group = []
        for c in calls + [{}]:
            if c.get('call') in ('check', 'check.judges'):
                heavy = HEAVY in str(c.get('model'))
                rows_of[arm, 'calls of a cart judgment'] += 1
                rows_of[arm, 'by the heavy model'] += heavy
                rows_of[arm, 'heavy, reply unread'] += heavy and bool(c.get('unread'))
                rows_of[arm, 'with a status (failed)'] += 'status' in c
                group.append(c)
            elif group:
                answered = [g for g in group if 'status' not in g]
                read = [g for g in answered if not g.get('unread')]
                judged[arm, bool(answered) and HEAVY in str(answered[-1].get('model')), sum(g.get('usd') or 0 for g in group) >= 0.004, bool(read) and HEAVY in str(read[-1].get('model'))] += 1
                group = []
        refused = any(e.get('kind') == 'spend_skip' and 'haiku' in str(e.get('model')) for e in trace)
        stops[arm, 'episodes'] += 1
        stops[arm, 'light call refused'] += refused
        stops[arm, 'then the pass by code ran'] += refused and bool(kinds['code_pass'])
        stops[arm, 'then declined for a short cart'] += refused and bool(kinds['forced_refuse'])
        stops[arm, 'then ordered'] += refused and bool(ep.get('orders'))
        if basket and ep['task'].startswith(basket):
            brief = next((e.get('brief') for e in trace if e.get('kind') == 'brief'), None) or {}
            goals = sum(p['category'] == 'correct' for p in (((ep.get('verdict') or {}).get('details') or [{}])[0].get('parts') or []))
            first[arm, 'runs'] += 1
            first[arm, 'first reading gave the whole order a budget'] += bool(kinds['brief_rechecked'])
            first[arm, 'reading kept'] += brief.get('budget') is not None
            first[arm, 'goals met when kept'] += goals if brief.get('budget') is not None else 0
        for k in events:
            had[arm, k] += bool(kinds[k])
        if '+' not in ep['task'] and arm in task_arms:
            passed[ep['task']][arm] += bool((ep.get('verdict') or {}).get('correct'))
            passed[ep['task']][arm, 'n'] += 1

print(f'runs read: {len(runs)}; arms: {", ".join(arms)}')
print('\n1. cart judgments: (last answering call heavy, at least $0.004 paid, last READ call heavy) -> judgments')
for arm in arms:
    rows = {k[1:]: v for k, v in judged.items() if k[0] == arm}
    print(f"   {arm:7s} " + '; '.join(f'{k}: {v}' for k, v in sorted(rows.items())) + ' | ' + ', '.join(f'{k[1]} {v}' for k, v in rows_of.items() if k[0] == arm))
print('   all arms: ' + '; '.join(f'{key}: {sum(v for k, v in judged.items() if k[1:] == key)}' for key in sorted({k[1:] for k in judged})))
print('\n2. episodes in which the guard refused a call of the light model')
for arm in arms:
    print(f"   {arm:7s} " + ', '.join(f'{k[1]} {v}' for k, v in stops.items() if k[0] == arm))
print('   all arms: ' + ', '.join(f'{name} {sum(v for k, v in stops.items() if k[1] == name)}' for name in ('episodes', 'light call refused', 'then the pass by code ran', 'then declined for a short cart', 'then ordered')))
if basket:
    print(f'\n3. the first reading of the request of basket {basket}...')
    for arm in arms:
        if first[arm, 'runs']:
            print(f"   {arm:7s} " + ', '.join(f'{k[1]} {v}' for k, v in first.items() if k[0] == arm))
    print('   all arms: ' + ', '.join(f'{name} {sum(v for k, v in first.items() if k[1] == name)}' for name in ('runs', 'first reading gave the whole order a budget', 'reading kept', 'goals met when kept')))
if events:
    print('\n4. episodes that carry each trace kind')
    for arm in arms:
        print(f"   {arm:7s} " + ', '.join(f'{k} {had[arm, k]}' for k in events) + f" (of {stops[arm, 'episodes']})")
if task_arms:
    print(f'\n5. passes by one-item task (cells A to D, {" / ".join(task_arms)}), sorted by {task_arms[-1]} less {task_arms[0]}')
    table = sorted(passed.items(), key=lambda kv: kv[1][task_arms[-1]] - kv[1][task_arms[0]])
    for task, c in table:
        diff = c[task_arms[-1]] - c[task_arms[0]]
        print(f"   {task}  " + '  '.join(f'{c[a]:2d}/{c[a, "n"]}' for a in task_arms) + f'   {diff:+d}' + ('  <<' if diff <= -3 else '  >>' if diff >= 3 else ''))
    print('   all tasks:  ' + '  '.join(f'{sum(c[a] for c in passed.values())}/{sum(c[a, "n"] for c in passed.values())}' for a in task_arms))
