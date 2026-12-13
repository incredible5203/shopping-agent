"""The cart judgments of each arm: how many ran on which model, what they were sent and what they cost.

Reads the model-call record of every one-item episode (trace kind calls) of the run folders CELL-ARM-sSEED under
the root given, for the arms named. Calls are grouped by kind (check.judges is the cart judgment on the heavy
model or its stand-in; check the light check; audit.dear the heavy end audit; plan the question plan).

usage: python3 -I -B judge_calls.py RUN_ROOT ARM [ARM ...] [--seeds DIGITS]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]
seeds = None
if '--seeds' in args:
    i = args.index('--seeds')
    seeds = set(args[i + 1])
    del args[i:i + 2]
root, arms = args[0].rstrip('/'), args[1:]
agg = collections.defaultdict(list)
episodes = collections.Counter()
for arm in arms:
    for d in glob.glob(f'{root}/*-{arm}-s[0-9]'):
        if not os.path.isdir(d):
            continue
        cell, _, seed = os.path.basename(d).rsplit('-', 2)
        if cell not in ('A', 'B', 'C', 'D') or (seeds and seed[1:] not in seeds):
            continue
        for f in glob.glob(d + '/events/*.json'):
            trace = [e for e in json.load(open(f)) if isinstance(e, dict)]
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            if not any((c.get('usd') or 0) > 0 for c in calls):
                continue
            episodes[arm] += 1
            for c in calls:
                agg[(arm, str(c.get('call')), 'heavy' if 'sonnet' in str(c.get('model')) else 'light')].append(c)
print('arm     episodes   call           model   calls   per 100 episodes   usd mean / median / largest     input tokens mean   output mean   thinking mean')
for (arm, call, model), cs in sorted(agg.items()):
    if not (call.startswith('check') or call in ('plan', 'audit.dear')):
        continue
    u = sorted(c.get('usd') or 0 for c in cs)
    mean = lambda k: sum(c.get(k) or 0 for c in cs) / len(cs)
    print(f"{arm:7s} {episodes[arm]:6d}     {call:14s} {model:6s} {len(cs):5d}   {100 * len(cs) / episodes[arm]:10.0f}         {sum(u) / len(u):.4f} / {u[len(u) // 2]:.4f} / {u[-1]:.4f}     "
          f"{mean('in'):12.0f}   {mean('out'):10.0f}   {mean('thought'):10.0f}")
