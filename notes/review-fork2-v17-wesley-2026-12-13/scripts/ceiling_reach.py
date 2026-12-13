"""Where the spend guard moves the plan call from the heavy model to the light one: measured in fork_2's own runs,
then the same arithmetic applied to the item counts and step limits of the race tasks (an estimate, labelled so).

The guard (agent_v17.py, heavy_plan_fits): the heavy plan is allowed when
    spend so far + (prompt chars * 1e-6 + 0.012) * 1.25 + steps left * 0.00015 <= 0.0377.
Measured here from the recorded runs: the plan prompt's size in chars by number of items, the spend before the
plan, the steps used before it. Applied to races 50-52: each task's item count and step limit. The prompt size
in a race world is not public; the estimate uses the recorded sizes and shows a band of 0.8x to 1.3x of them.

usage: python3 -I -B ceiling_reach.py <dir with runs5x.pkl>
"""
import collections
import glob
import json
import os
import pickle
import statistics
import sys

F = '/work/_tensor/oro/private/oro/forks/fork_2'
E = F + '/eval'
CEILING, RATE, OUT, MARGIN, STEP = 0.0377, 1e-06, 0.012, 1.25, 0.00015
head = None
for line in open(F + '/agent_v17.py'):
    if line.startswith('PLAN = '):
        head = line[len("PLAN = '"):][:60]
        break

eps = []
for run in sorted(glob.glob(E + '/run[67][0-9]-*')):
    name = os.path.basename(run)
    if int(name[3:5]) < 64:
        continue
    chars = {}
    for line in open(run + '/calls.jsonl'):
        try:
            d = json.loads(line)
        except Exception:
            continue
        msgs = (d.get('request') or {}).get('messages') or []
        text = msgs[0].get('content') if msgs else ''
        if isinstance(text, list):
            text = ''.join(p.get('text', '') for p in text if isinstance(p, dict))
        if isinstance(text, str) and text.startswith(head):
            chars.setdefault(d.get('episode'), sum(len(m.get('content')) if isinstance(m.get('content'), str) else sum(len(p.get('text', '')) for p in m.get('content') or [] if isinstance(p, dict)) for m in msgs))
    for f in sorted(glob.glob(run + '/events/*.json')):
        tr = [e for e in json.load(open(f)) if isinstance(e, dict)]
        brief = next((e.get('brief') for e in tr if e.get('kind') == 'brief'), {}) or {}
        calls = (next((e for e in tr if e.get('kind') == 'calls'), {}) or {}).get('model') or []
        before, model = 0.0, None
        for c in calls:
            if c.get('call') == 'plan':
                model = 'heavy' if 'sonnet' in (c.get('model') or '') else 'light'
                break
            before += c.get('usd') or 0.0
        if model is None:
            continue
        used = 0
        for e in tr:
            if e.get('kind') == 'plan':
                break
            if e.get('kind') == 'turn':
                used += len(e.get('calls') or [])
        key = os.path.basename(f)[:-5]
        ep = next((v for k, v in chars.items() if k and (k.replace(':', '-') == key or key.endswith(k.split(':')[-1]))), None)
        eps.append(dict(basket='+' in key, items=len(brief.get('items') or []), limit=brief.get('steps'), before=before, used=used, model=model, chars=ep))

mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
print('== recorded runs (v12-v17 smokes): the plan prompt by number of items ==')
print('   items  episodes  prompt chars mean (min-max)   spend before the plan   steps used before   step limit mean   plan on heavy')
by = collections.defaultdict(list)
for e in eps:
    by[e['items']].append(e)
for n, rs in sorted(by.items()):
    cs = [r['chars'] for r in rs if r['chars']]
    print(f"   {n:5d}  {len(rs):8d}  {mean(cs):8.0f} ({min(cs) if cs else 0}-{max(cs) if cs else 0})        {mean([r['before'] for r in rs]):.4f}                {mean([r['used'] for r in rs]):5.1f}             {mean([r['limit'] for r in rs if r['limit']]):6.0f}          {sum(r['model'] == 'heavy' for r in rs)}/{len(rs)}")

# the single-task runs' tasks: how many lines their correct orders have
lines = collections.Counter()
correct_tasks = collections.defaultdict(set)
for run in sorted(glob.glob(E + '/run[67][0-9]-*')):
    name = os.path.basename(run)
    if int(name[3:5]) < 64 or 'basket' in name or not os.path.exists(run + '/episodes.jsonl'):
        continue
    for line in open(run + '/episodes.jsonl'):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if (d.get('verdict') or {}).get('correct') and d.get('orders'):
            n = len(d['orders'][-1].get('lines') or [])
            lines[n] += 1
            correct_tasks[d.get('task')].add(n)
print(f"\n   single-task runs 64-76: correct orders by number of lines {dict(lines)}; tasks with a correct order {len(correct_tasks)}, all of one line in {sum(v == {1} for v in correct_tasks.values())}")

# the guard's own arithmetic on the recorded episodes: does it reproduce the recorded choice?
ok = n = 0
for e in eps:
    if not e['chars'] or not e['limit']:
        continue
    fits = e['before'] + (e['chars'] * RATE + OUT) * MARGIN + (e['limit'] - e['used']) * STEP <= CEILING
    n += 1
    ok += fits == (e['model'] == 'heavy')
print(f"\n   the arithmetic reproduces the recorded model choice in {ok} of {n} episodes")

one = [e['chars'] for e in eps if e['items'] == 1 and e['chars']]
many = [(e['items'], e['chars']) for e in eps if e['items'] > 1 and e['chars']]
base = statistics.median(one)
per = statistics.median([(c - base) / (i - 1) for i, c in many]) if many else 0.0
before = statistics.median([e['before'] for e in eps])
used1 = statistics.median([e['used'] for e in eps if e['items'] == 1])
print(f"   model used below: prompt chars = {base:.0f} + {per:.0f} per further item; spend before the plan {before:.4f}; steps used before the plan {used1:.0f} + 2 per further item")

print('\n== the same arithmetic on the race tasks (ESTIMATE: prompt size taken from the recorded runs, scaled 0.8x / 1.0x / 1.3x) ==')
tasks = {}
for race in (50, 51, 52):
    for r in pickle.load(open(os.path.join(sys.argv[1], f'runs{race}.pkl'), 'rb')):
        t = tasks.setdefault((race, r['task']), dict(items=r['items'], limit=r['limit'], shape=r['shape'], passers=r['task_passers'], sasu_v8=0, train=0))
        if r['agent'] in ('sasu_v8', 'train') and r['passed']:
            t[r['agent']] += 1
print('   items   tasks   plan on the light model at 0.8x / 1.0x / 1.3x      passes on the tasks moved at 1.0x: sasu_v8 / train (3 races, 2 runs a task)')
tot = collections.Counter()
for n in (1, 2, 3, 4, 5):
    ts = [t for t in tasks.values() if (t['items'] == n if n < 5 else t['items'] >= 5)]
    cells = []
    moved = []
    for scale in (0.8, 1.0, 1.3):
        m = [t for t in ts if t['limit'] and before + ((base + per * (t['items'] - 1)) * scale * RATE + OUT) * MARGIN + (t['limit'] - used1 - 2 * (t['items'] - 1)) * STEP > CEILING]
        cells.append(len(m))
        tot[scale] += len(m)
        if scale == 1.0:
            moved = m
    tot['tasks'] += len(ts)
    print(f"   {str(n) + ('+' if n == 5 else ''):5s}   {len(ts):5d}        {cells[0]:3d} / {cells[1]:3d} / {cells[2]:3d}                                   {sum(t['sasu_v8'] for t in moved)} / {sum(t['train'] for t in moved)}")
print(f"   all     {tot['tasks']:5d}        {tot[0.8]:3d} / {tot[1.0]:3d} / {tot[1.3]:3d}   = {tot[0.8] / tot['tasks']:.0%} / {tot[1.0] / tot['tasks']:.0%} / {tot[1.3] / tot['tasks']:.0%} of the race tasks")
