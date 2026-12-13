"""How the per-episode spend ceiling acts in fork_2's own recorded runs (v12-v17 smokes, run64-run77).

Per episode, from the agent's trace: the final cost, whether the plan ran on the light model (plan_light), how many
heavy-model calls were skipped for spend (spend_skip), the cost guesses that caused it, loop turns, steps, and the
verdicts. Episodes are split into single-task and four-goal baskets.

usage: python3 -I -B ceiling_local.py
"""
import collections
import glob
import json
import os
import statistics

E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
rows = []
for run in sorted(glob.glob(E + '/run[67][0-9]-*')):
    name = os.path.basename(run)
    n = int(name[3:5])
    if n < 64:
        continue
    verdicts = {}
    ep = os.path.join(run, 'episodes.jsonl')
    if os.path.exists(ep):
        for line in open(ep):
            try:
                d = json.loads(line)
            except Exception:
                continue
            key = d.get('episode') or d.get('task_id') or d.get('id')
            verdicts[str(key)] = d
    for f in sorted(glob.glob(run + '/events/*.json')):
        tr = json.load(open(f))
        kinds = collections.Counter(e.get('kind') for e in tr if isinstance(e, dict))
        end = next((e for e in reversed(tr) if isinstance(e, dict) and e.get('kind') == 'end'), {})
        brief = next((e.get('brief') for e in tr if isinstance(e, dict) and e.get('kind') == 'brief'), {}) or {}
        skips = [e for e in tr if isinstance(e, dict) and e.get('kind') == 'spend_skip']
        light = [e for e in tr if isinstance(e, dict) and e.get('kind') == 'plan_light']
        calls = next((e for e in tr if isinstance(e, dict) and e.get('kind') == 'calls'), {})
        models = collections.Counter((c.get('model') or '').split('/')[-1] for c in calls.get('model') or [])
        rows.append(dict(run=name, version=name.split('-')[1], basket='+' in os.path.basename(f), items=len(brief.get('items') or []),
                         cost=end.get('cost'), steps=end.get('steps'), limit=brief.get('steps'), calls=end.get('calls'),
                         turns=kinds['turn'], plan_light=bool(light), skips=len(skips),
                         guesses=[e.get('guess') for e in skips + light], at_cost=[e.get('cost') for e in skips + light],
                         sonnet=sum(v for k, v in models.items() if 'sonnet' in k), haiku=sum(v for k, v in models.items() if 'haiku' in k)))

mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
print('ceiling in the agent: SPEND_CEILING = min(0.8*2/30, 0.8*5/90) - 0.0067 = 0.0377 (hard), soft = 0.7 * hard = 0.0264; the source: 0.078 hard, 0.055 soft')
print('\n== per version and episode kind ==')
print('   version kind     episodes  cost mean / max   share of ceiling(mean)  plan on light model  episodes with a heavy call skipped  skipped calls  sonnet calls/ep  turns/ep  steps/limit')
for v in sorted({r['version'] for r in rows}):
    for basket in (False, True):
        rs = [r for r in rows if r['version'] == v and r['basket'] == basket and r['cost'] is not None]
        if not rs:
            continue
        print(f"   {v:7s} {'basket4' if basket else 'single ':8s} {len(rs):6d}    {mean([r['cost'] for r in rs]):.4f} / {max(r['cost'] for r in rs):.4f}      {mean([r['cost'] for r in rs]) / 0.0377:5.0%}"
              f"              {sum(r['plan_light'] for r in rs):3d}/{len(rs):<3d}              {sum(r['skips'] > 0 for r in rs):3d}/{len(rs):<3d}                    {sum(r['skips'] for r in rs):4d}"
              f"          {mean([r['sonnet'] for r in rs]):.2f}          {mean([r['turns'] for r in rs]):.1f}     {mean([r['steps'] / r['limit'] for r in rs if r['limit']]):.0%}")
allg = [g for r in rows for g in r['guesses'] if g]
allc = [c for r in rows for c in r['at_cost'] if c is not None]
print(f"\ncost guesses that denied a heavy call: n={len(allg)}, median {statistics.median(allg):.4f}, min {min(allg):.4f}, max {max(allg):.4f};"
      f" spend already made at that moment: median {statistics.median(allc):.4f}, max {max(allc):.4f}")
eps = [r for r in rows if r['cost'] is not None]
print(f"episodes whose final cost reached the soft cap 0.0264: {sum(r['cost'] >= 0.0264 for r in eps)}/{len(eps)}; the hard cap 0.0377: {sum(r['cost'] >= 0.0377 for r in eps)}/{len(eps)}")
print(f"episodes with a heavy call denied whose final cost stayed under half the ceiling (0.0189): {sum(1 for r in eps if (r['skips'] or r['plan_light']) and r['cost'] < 0.0189)}/{sum(1 for r in eps if r['skips'] or r['plan_light'])}")
