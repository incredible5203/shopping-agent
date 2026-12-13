"""Where two arms that differ only in their spend limits part: paired episodes, by what the guard did in each.

Reads run folders CELL-ARM-sSEED under the root given (one-item cells and baskets). For every episode of the two
arms: the outcome, the cost, the heavy calls made by kind, the heavy calls the guard refused (trace kind
spend_skip), and the model of the cart judges. Pairs are the same cell, seed and task.

Prints: (1) per arm, episodes by what the guard did; (2) the pass rate of each arm split by whether the reference
arm's episode had a refused heavy call; (3) the pairs won by one arm only, with what differed.

usage: python3 -I -B guard_effect.py RUN_ROOT REF ARM [--seeds DIGITS]
"""
import collections
import glob
import json
import math
import os
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]
seeds = None
if '--seeds' in args:
    i = args.index('--seeds')
    seeds = set(args[i + 1])
    del args[i:i + 2]
root, ref, arm = args[0].rstrip('/'), args[1], args[2]
HEAVY = 'sonnet'
rows = {}
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
        continue
    cell, name, seed = os.path.basename(run).rsplit('-', 2)
    if name not in (ref, arm) or (seeds and seed[1:] not in seeds):
        continue
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        task = ep['task']
        path = f"{run}/events/{ep['slot']}-{task}.json"
        if not os.path.exists(path):
            continue
        trace = [e for e in json.load(open(path)) if isinstance(e, dict)]
        calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
        heavy = collections.Counter(str(c.get('call')) for c in calls if HEAVY in str(c.get('model')))
        light = collections.Counter(str(c.get('call')) for c in calls if HEAVY not in str(c.get('model')))
        skips = [e for e in trace if e.get('kind') == 'spend_skip']
        v = ep.get('verdict') or {}
        if '+' in task:
            goals = v.get('goals') or v.get('parts') or []
            correct = bool(v.get('correct'))
        else:
            correct = bool(v.get('correct'))
        rows[(cell, name, seed, task)] = dict(correct=correct, category=v.get('category'), cost=ep.get('cost_usd') or 0.0, heavy=heavy, light=light, skips=len(skips),
                                              skip_at=[round(e.get('cost') or 0, 4) for e in skips], steps=len(ep.get('world_calls') or []),
                                              judge_heavy=sum(n for k, n in heavy.items() if k.startswith('check')), judge_light=sum(n for k, n in light.items() if k.startswith('check')),
                                              usd_heavy=sum(c.get('usd') or 0 for c in calls if HEAVY in str(c.get('model'))), usd_light=sum(c.get('usd') or 0 for c in calls if HEAVY not in str(c.get('model'))),
                                              loop=sum(1 for c in calls if c.get('call') == 'loop'), basket='+' in task)

one = {k: r for k, r in rows.items() if not r['basket']}
print(f'one-item episodes: {ref} {sum(1 for k in one if k[1] == ref)}, {arm} {sum(1 for k in one if k[1] == arm)}; baskets: {ref} {sum(1 for k, r in rows.items() if k[1] == ref and r["basket"])}, {arm} {sum(1 for k, r in rows.items() if k[1] == arm and r["basket"])}')
print('\n1. one-item episodes of each arm, by what the guard did')
print('   arm      episodes   passed    with a refused heavy call   refused calls   heavy judges   light judges   no judge at all   heavy plan   cost mean   heavy share of cost   loop calls mean')
for name in (ref, arm):
    rs = [r for k, r in one.items() if k[1] == name]
    n = len(rs)
    print(f"   {name:7s} {n:6d}   {sum(r['correct'] for r in rs) / n:6.1%}   {sum(1 for r in rs if r['skips']):10d} ({sum(1 for r in rs if r['skips']) / n:4.0%})        {sum(r['skips'] for r in rs):6d}        {sum(r['judge_heavy'] for r in rs):6d}        {sum(r['judge_light'] for r in rs):6d}"
          f"        {sum(1 for r in rs if not r['judge_heavy'] and not r['judge_light']):6d}        {sum(1 for r in rs if r['heavy']['plan']):6d}      {sum(r['cost'] for r in rs) / n:.4f}      {sum(r['usd_heavy'] for r in rs) / max(sum(r['cost'] for r in rs), 1e-9):5.0%}            {sum(r['loop'] for r in rs) / n:5.1f}")
print('   heavy calls by kind, per 100 episodes: ' + '; '.join(f"{name}: " + ', '.join(f'{k} {n * 100 / max(sum(1 for q in one if q[1] == name), 1):.0f}' for k, n in sum((r['heavy'] for q, r in one.items() if q[1] == name), collections.Counter()).most_common(8)) for name in (ref, arm)))

print(f'\n2. pairs (the same cell, seed and task), split by what the guard did in the {ref} episode')
print(f'   {ref} episode                         pairs   {ref} passed   {arm} passed   {arm} only   {ref} only    net     z')
groups = (('had a refused heavy call', lambda r: r['skips'] > 0), ('had none', lambda r: r['skips'] == 0),
          ('judged its cart with the heavy model', lambda r: r['judge_heavy'] > 0), ('judged with the light model only', lambda r: r['judge_heavy'] == 0 and r['judge_light'] > 0),
          ('had no cart judge', lambda r: r['judge_heavy'] == 0 and r['judge_light'] == 0), ('all', lambda r: True))
pairs = [(k, r, one.get((k[0], arm, k[2], k[3]))) for k, r in one.items() if k[1] == ref]
pairs = [(k, r, o) for k, r, o in pairs if o]
for label, pick in groups:
    ps = [(r, o) for _, r, o in pairs if pick(r)]
    if not ps:
        continue
    w = sum(1 for r, o in ps if o['correct'] and not r['correct'])
    l = sum(1 for r, o in ps if r['correct'] and not o['correct'])
    z = (w - l) / math.sqrt(w + l) if w + l else 0.0
    print(f"   {label:38s} {len(ps):5d}   {sum(r['correct'] for r, _ in ps) / len(ps):9.1%}   {sum(o['correct'] for _, o in ps) / len(ps):9.1%}   {w:7d}   {l:8d}   {w - l:+5d}   {z:+.2f}")

print(f'\n3. the pairs won by one arm only: what differed (cost; heavy judges/light judges; refused heavy calls; steps; how the losing episode ended)')
for title, pick in ((f'{arm} only', lambda r, o: o['correct'] and not r['correct']), (f'{ref} only', lambda r, o: r['correct'] and not o['correct'])):
    ps = [(k, r, o) for k, r, o in pairs if pick(r, o)]
    c = collections.Counter()
    for k, r, o in ps:
        c[f'{ref} had a refused heavy call'] += r['skips'] > 0
        c[f'{arm} had a refused heavy call'] += o['skips'] > 0
        c[f'{arm} ran more heavy judges than {ref}'] += o['judge_heavy'] > r['judge_heavy']
        c[f'{arm} cost above the ceiling'] += o['cost'] > 0.0377
        c[f'{arm} cost more'] += o['cost'] > r['cost']
        c['the losing episode: ' + str((r if title.startswith(arm) else o)['category'])] += 1
    print(f'   {title}: {len(ps)} pairs; ' + '; '.join(f'{k} {v}' for k, v in sorted(c.items())))
    for k, r, o in sorted(ps)[:40]:
        print(f"      {k[0]:3s} {k[2]} {k[3]}: {ref} ${r['cost']:.4f} judges {r['judge_heavy']}/{r['judge_light']} refused {r['skips']} steps {r['steps']:2d} {str(r['category'])[:22]:22s} | {arm} ${o['cost']:.4f} judges {o['judge_heavy']}/{o['judge_light']} refused {o['skips']} steps {o['steps']:2d} {str(o['category'])[:22]}")
