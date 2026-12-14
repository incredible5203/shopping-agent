"""How often the cart check lists alternatives "for a line no record proves", and basket goals by task, per arm.

Written for one question of the v18 briefing: what changes when seven functions of class P return to the source.
One of them is CartFit.states_needs, the proof of a need. The fork's cart check (class E) reads it: a cart line
that no record proves gets a list of the item's other listings that no record rules out, and the judge may name
one of them as better.

Reads run folders CELL-ARM-sSEED under the root given. Per arm, for one-item cells and for baskets: the cart checks
made and those that carry that list. Then, for baskets, the goals correct per task and arm, for the tasks on which
the arms differ by three goals or more.

usage: python3 -I -B unproven_lines.py RUN_ROOT ARM [ARM ...]
"""
import collections
import glob
import json
import sys

sys.dont_write_bytecode = True
root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
MARK = 'for a line no record proves'
c = collections.defaultdict(collections.Counter)
goals = collections.defaultdict(collections.Counter)
for arm in arms:
    for run in sorted(glob.glob(f'{root}/*-{arm}-s[0-9]')):
        cell = run.split('/')[-1].split('-')[0]
        kind = 'baskets' if cell.startswith('K') else 'one-item'
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            if kind != 'baskets':
                continue
            done = {}
            for d in (ep.get('verdict') or {}).get('details') or []:
                if isinstance(d, dict):
                    for part in d.get('parts') or []:
                        done[part['task']] = part.get('category') == 'correct'
            for t in ep['task'].split('+'):
                goals[t][arm, 'goals'] += 1
                goals[t][arm] += bool(done.get(t))
        for line in open(run + '/calls.jsonl'):
            if 'RECORDS OF THE CART' not in line:
                continue
            r = json.loads(line)
            try:
                prompt = r['request']['messages'][-1]['content']
            except Exception:
                continue
            if not isinstance(prompt, str) or 'RECORDS OF THE CART' not in prompt:
                continue
            c[arm, kind]['checks'] += 1
            c[arm, kind]['with the list'] += MARK in prompt
print('cart checks, and those that list alternatives for a line no record proves')
print(f"{'arm':10s} {'one-item cells':>28s} {'baskets':>28s}")
for arm in arms:
    print(f"{arm:10s} " + ' '.join(f"{c[arm, k]['with the list']:6d} of {c[arm, k]['checks']:4d} ({c[arm, k]['with the list'] / max(c[arm, k]['checks'], 1):4.0%})      " for k in ('one-item', 'baskets')))
print('\nbasket goals correct, by task, where the arms differ by three or more (goals a task and arm: ' + str(max((g[arms[0], 'goals'] for g in goals.values()), default=0)) + ')')
print(f"{'task':16s} " + ' '.join(f'{a:>8s}' for a in arms))
for t in sorted(goals):
    row = [goals[t][a] for a in arms]
    if max(row) - min(row) >= 3:
        print(f'{t:16s} ' + ' '.join(f'{x:8d}' for x in row))
print(f"{'all goals':16s} " + ' '.join(f'{sum(goals[t][a] for t in goals):8d}' for a in arms))
