"""Early declines of fork_2's baskets on the replica, read from the agent's own traces.

For the early-decline root-cause analysis (early-decline-root-cause-2026-12-15.md). The race bodies carry no time and
no cost; the agent's trace on the replica carries both, and names the part of the code that issued each step. Every
recorded basket of three items and more is read once (the same trace file linked from several folders is counted
once).

Parts:
  1  baskets by the line and loop rules of their agent file (read from the file: the line, whether the loop has the
     soft clause, whether calls are checked before they are sent): declines; early declines (under 70% of max_steps)
     by cause:
       starved  the spend guard refused a call (spend_skip) and `finish` issued the decline
       model's  the decline is the model's own call (issued in run_calls)
       other
     and the median steps, loop calls, end clock and cost, and the clock and cost when step 60 was reached
  2  the light model's loop calls by prompt size: the cached share and the cost
  3  the light model's prices, fitted (least squares) on its recorded calls: uncached input, cached input, output
  4  raw observation characters per step in these baskets (compare race_endings.py, part 5)
  5  seconds per step and model seconds by kind of call: sasu_v8 (the control of fork_2's eval runs 07 and 11)
     against fork versions on the same four-item baskets

usage: python3 -I -B local_endings.py
"""
import collections
import glob
import json
import os
import re
import statistics
import sys

sys.dont_write_bytecode = True
RUNS = '/work/_tensor/oro/local-runs'
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
ROOTS = sorted(glob.glob(f'{RUNS}/wesley-2026-12-13/e*')) + [f'{RUNS}/anthony-2026-12-15/{d}' for d in ('p1', 'p2', 'v19k6', 'v21-p2')]
EARLY = 0.70
SOFT = 'self.loop_calls < self.limits.loop_calls or self.cost < self.limits.spend_soft'


def med(xs, digits=4):
    return round(statistics.median(xs), digits) if xs else '-'


def rules_of(path):
    text = open(path).read()
    share = re.search(r'^CAP_SHARE = ([0-9.]+)', text, re.M)
    if 'self.spend_hard = 0.078' in text:
        line = 0.078
    elif share:
        line = round(min(float(share.group(1)) * cap / tasks - 0.0067 for cap, tasks in ((2.0, 30), (5.0, 90))), 4)
    else:
        line = None
    return line, SOFT in text, 'def fits(self' in text


def episodes():
    seen = set()
    for root in ROOTS:
        for folder in sorted(glob.glob(os.path.join(root, '*'))):
            if not os.path.exists(os.path.join(folder, 'episodes.jsonl')):
                continue
            files = glob.glob(os.path.join(folder, 'artifacts', '*.py'))
            for ep in (json.loads(x) for x in open(os.path.join(folder, 'episodes.jsonl'))):
                task, slot = ep['task'], ep['slot']
                if task.count('+') < 2:
                    continue
                events = os.path.join(folder, 'events', f'{slot}-{task}.json')
                world = os.path.join(folder, 'worlds', f'{slot}-{task}.json')
                if not (os.path.exists(events) and os.path.exists(world)) or os.path.realpath(events) in seen:
                    continue
                trace = json.load(open(events))
                sig = (task, json.dumps(trace[-1], sort_keys=True)[:2000] if trace else '')
                if sig in seen:
                    continue
                seen.update({os.path.realpath(events), sig})
                art = [a for a in files if os.path.basename(a).startswith(slot + '-')]
                yield folder, task, trace, json.load(open(world)), (rules_of(art[0]) if art else (None, None, None))


rows, loop_calls, light_calls, obs_per_step = [], [], [], []
for folder, task, trace, world, rules in episodes():
    record = next((e for e in trace if isinstance(e, dict) and e.get('kind') == 'calls'), None) or {'model': [], 'steps': []}
    end = next((e for e in trace if isinstance(e, dict) and e.get('kind') == 'end'), {})
    kinds = collections.Counter(e.get('kind') for e in trace if isinstance(e, dict))
    srows, model = record['steps'], record['model']
    t60 = next((s[1] for s in srows if s[0] >= 60), None)
    rows.append(dict(folder=os.path.relpath(folder, RUNS), rules=rules, steps=len(world.get('calls') or []), mx=world.get('max_steps'),
                     term=world.get('termination_code'), cost=end.get('cost') or 0.0, at=end.get('at') or 0.0, kinds=kinds,
                     loops=sum(1 for r in model if str(r.get('call')) == 'loop'), last=str(srows[-1][2]) if srows else '',
                     t60=t60, c60=round(sum(r.get('usd') or 0 for r in model if (r.get('at') or 0) <= t60), 4) if t60 is not None else None))
    for r in model:
        if r.get('model') == 'anthropic/claude-haiku-5.5' and isinstance(r.get('usd'), (int, float)) and r.get('in'):
            light_calls.append((r['in'] - (r.get('cached') or 0), r.get('cached') or 0, r.get('out') or 0, r['usd']))
            if str(r.get('call')) == 'loop':
                loop_calls.append((r['in'], r.get('cached') or 0, r.get('out') or 0, r['usd']))
    observed = world.get('canonical_observations') or []
    if observed:
        obs_per_step.append(sum(len(json.dumps(o, default=str)) for o in observed) / len(observed))

print(f'1. baskets of three items and more: {len(rows)} episodes (each trace read once)')
groups = collections.defaultdict(list)
for r in rows:
    groups[r['rules']].append(r)
for (line, soft, fits), rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
    declined = [r for r in rs if r['term'] == 'declined']
    early = [r for r in declined if r['mx'] and r['steps'] < EARLY * r['mx']]
    starved = [r for r in early if r['kinds']['spend_skip'] and r['last'].startswith('finish')]
    models = [r for r in early if r['last'].startswith('run_calls')]
    reached = [r for r in rs if r['t60'] is not None]
    print(f'   line ${line}, soft clause {soft}, check before calls {fits}: {len(rs)} episodes; declined {len(declined)}; early declines {len(early)} '
          f'({len(early) / len(rs):.1%}): starved {len(starved)}, model\'s {len(models)}, other {len(early) - len(starved) - len(models)}')
    print(f'      medians: steps {med([r["steps"] for r in rs], 1)}, loop calls {med([r["loops"] for r in rs], 1)}, end clock {med([r["at"] for r in rs], 0)} s, '
          f'cost ${med([r["cost"] for r in rs])}; at step 60 ({len(reached)} episodes reach it): clock {med([r["t60"] for r in reached], 0)} s, cost ${med([r["c60"] for r in reached])}')
    for r in early:
        k = r['kinds']
        cause = 'starved' if r in starved else "model's" if r in models else 'other'
        print(f'      {cause:8s} {r["folder"]:42s} {r["steps"]:3d}/{r["mx"]} steps, loop calls {r["loops"]:2d}, cost ${r["cost"]:.4f}, end {r["at"]:.0f} s, '
              f'refused calls {k["spend_skip"]}, holds {k["decline_held"]}, fills {k["decline_filled"]}, issued by {r["last"]}')

print("2. the light model's loop calls by prompt size")
for lo, hi in ((0, 10000), (10000, 20000), (20000, 30000), (30000, 45000), (45000, 70000), (70000, 10 ** 9)):
    sel = [c for c in loop_calls if lo <= c[0] < hi]
    if sel:
        print(f'   {lo:>6}-{hi if hi < 10 ** 9 else "":<6} input tokens: {len(sel):6d} calls; cached share {med([c[1] / c[0] for c in sel], 2)}; '
              f'cost median ${med([c[3] for c in sel], 5)}; output tokens median {med([c[2] for c in sel], 0)}')

print("3. the light model's prices, fitted on its recorded calls (per million tokens)")
S = [[0.0] * 3 for _ in range(3)]
t = [0.0] * 3
for u, c, o, usd in light_calls:
    v = (u, c, o)
    for i in range(3):
        t[i] += v[i] * usd
        for j in range(3):
            S[i][j] += v[i] * v[j]
for i in range(3):
    p = max(range(i, 3), key=lambda r: abs(S[r][i]))
    S[i], S[p], t[i], t[p] = S[p], S[i], t[p], t[i]
    for r in range(i + 1, 3):
        f = S[r][i] / S[i][i]
        S[r] = [a - f * b for a, b in zip(S[r], S[i])]
        t[r] -= f * t[i]
x = [0.0] * 3
for i in reversed(range(3)):
    x[i] = (t[i] - sum(S[i][k] * x[k] for k in range(i + 1, 3))) / S[i][i]
print(f'   {len(light_calls)} calls: uncached input ${x[0] * 1e6:.3f}, cached input ${x[1] * 1e6:.3f}, output ${x[2] * 1e6:.3f}')

print(f'4. raw observation characters per step in these baskets: median {med(obs_per_step, 0):,.0f} '
      f'(quartiles {[round(q) for q in statistics.quantiles(obs_per_step, n=4)] if len(obs_per_step) > 3 else "-"}) over {len(obs_per_step)} episodes')

print('5. seconds per step and model seconds by kind, on the same four-item baskets (fork_2 eval runs)')
for run, slot, name in (('run07-v8-vs-f2-longbasket4', 'X0', 'sasu_v8, run07'), ('run11-v8-vs-f2ph-longbasket4', 'X0', 'sasu_v8, run11'),
                        ('run77-f2v17-basket4-subject', 'X0', 'v17, run77'), ('run79-f2v18-basket4-subject', 'X0', 'v18, run79'),
                        ('run85-f2v21-basket4-subject', 'X0', 'v21, run85')):
    secs, count, wall, steps, n = collections.Counter(), collections.Counter(), 0.0, 0, 0
    for f in sorted(glob.glob(os.path.join(EVAL, run, 'events', f'{slot}-*.json'))):
        trace = json.load(open(f))
        record = next((e for e in trace if isinstance(e, dict) and e.get('kind') == 'calls'), None)
        end = next((e for e in trace if isinstance(e, dict) and e.get('kind') == 'end'), {})
        if not record:
            continue
        n += 1
        wall += end.get('at') or 0.0
        steps += len(record['steps'])
        for r in record['model']:
            k = str(r.get('call')).split('.')[0]
            secs[k] += r.get('seconds') or 0.0
            count[k] += 1
    if n:
        print(f'   {name:15s} {n} episodes: {wall / max(1, steps):.2f} s per step, model calls {sum(count.values()) / n:.1f} per episode; '
              + ', '.join(f'{k} {count[k]}/{secs[k]:.0f} s' for k, _ in secs.most_common(8)))
