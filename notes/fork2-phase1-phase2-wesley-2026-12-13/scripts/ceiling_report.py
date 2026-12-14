"""What the spend ceiling does to an arm, by the number of goals of the task: spending, the guard's events, outcomes.

Two arms that differ only in the ceiling are compared (v18 briefing, section 2.3). The guard of fork_2 acts in four
places, and each leaves a mark in the agent's trace or in the runner's log of calls:
  the plan      the first heavy call. It is made by the heavy model only if
                cost so far + guessed cost + STEP_ROOM x steps left <= ceiling; otherwise the light model plans
                (trace kind plan_light, which records the three terms). The guess is
                (characters of the prompt x 1e-6 + 0.012) x 1.25 before any heavy call has been seen, so it can be
                recomputed for every episode from the logged plan request;
  the judges    the cart judge is the heavy model while cost <= soft limit and cost + 0.02 <= ceiling;
  the loop      past its base count of calls the loop goes on only while cost < soft limit, and never past the ceiling;
  every call    refused when cost + guess > ceiling (trace kind spend_skip; dear_review_skipped for the review of a
                dear cart line); with less than $0.004 left the episode is closed by code (code_pass).

Reads run folders CELL-ARM-sSEED under the roots given. One-item cells are pooled as size 1; K<n> is size n.

Parts: 1 spending and outcomes by arm and size; 2 the guard's events; 3 the plan's arithmetic by size (what it
needs, and the step limit under which it fits at each ceiling); 4 the episodes in which a call of the light model
was refused, which is where the loop ends for want of money: the cost and the guess at the refusal, how they ended
and what they met; 5 pairs, same cell, seed and task (one-item: passes; baskets: goals), and the pairs of the
episodes of part 4; 6 the lines kept: the dearest episode of each arm, and the most an episode had spent when a
heavy call had just been paid.

Part 5 sets apart the pairs in which the two arms read the request's money differently: one gave a budget to the
whole order, the other to items only. That reading is the episode's first model call, made before any spend gate
and on the same prompt in both arms, so a difference there is not the ceiling's doing (brief_replay.py measures
how often the reading turns out each way).

usage: python3 -I -B ceiling_report.py REF ARM ROOT [ROOT ...] [--seeds DIGITS] [--ceilings REF_USD ARM_USD]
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
ceilings = (0.0377, 0.0489)
if '--ceilings' in args:
    i = args.index('--ceilings')
    ceilings = (float(args[i + 1]), float(args[i + 2]))
    del args[i:i + 3]
ref, arm, roots = args[0], args[1], args[2:]
HEAVY, STEP_ROOM, PLAN_HEAD = 'sonnet', 0.00015, 'You choose the questions a shopping agent sends to a shopper'
CEILING = {ref: ceilings[0], arm: ceilings[1]}
SOFT = {a: 0.7 * c for a, c in CEILING.items()}
BASE_LOOPS, ITEM_LOOPS = 42, 12


def chars_of(messages):
    return sum(len(m.get('content')) if isinstance(m.get('content'), str) else len(json.dumps(m.get('content'))) for m in messages)


rows = {}
for root in roots:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        if not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        cell, name, seed = os.path.basename(run).rsplit('-', 2)
        if name not in (ref, arm) or (seeds and seed[1:] not in seeds):
            continue
        plan_chars = {}
        for line in open(run + '/calls.jsonl'):
            c = json.loads(line)
            msgs = (c.get('request') or {}).get('messages') or []
            if msgs and isinstance(msgs[-1].get('content'), str) and msgs[-1]['content'].startswith(PLAN_HEAD):
                plan_chars.setdefault(c['episode'], chars_of(msgs))
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            task = ep['task']
            path = f"{run}/events/{ep['slot']}-{task}.json"
            if not os.path.exists(path):
                continue
            trace = [e for e in json.load(open(path)) if isinstance(e, dict)]
            kinds = collections.Counter(e.get('kind') for e in trace)
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            n = task.count('+') + 1
            v = ep.get('verdict') or {}
            if n > 1:
                d = (v.get('details') or [{}])[0]
                goals = {t: False for t in task.split('+')}
                goals.update({p['task']: p['category'] == 'correct' for p in d.get('parts') or []})
                complete, declined, steps = bool(d.get('complete')), bool(d.get('declined')), d.get('steps') or len(ep.get('world_calls') or [])
            else:
                goals = {task: bool(v.get('correct'))}
                complete, declined, steps = bool(v.get('correct')), bool(ep.get('declines')), len(ep.get('world_calls') or [])
            cost_at_last_loop, cum, loops, after_heavy = 0.0, 0.0, 0, 0.0
            for c in calls:
                cum += c.get('usd') or 0
                if c.get('call') == 'loop':
                    loops += 1
                    cost_at_last_loop = cum
                if HEAVY in str(c.get('model')):
                    after_heavy = cum
            pl = next((e for e in trace if e.get('kind') == 'plan_light'), None)
            brief = next((e.get('brief') for e in trace if e.get('kind') == 'brief'), None) or {}
            plan = [HEAVY in str(c.get('model')) for c in calls if c.get('call') == 'plan']
            skips = [e for e in trace if e.get('kind') == 'spend_skip']
            light_no = next((e for e in skips if 'haiku' in str(e.get('model'))), None)
            rows[(cell, name, seed, task)] = dict(
                n=n, goals=goals, complete=complete, declined=declined, steps=steps, cost=ep.get('cost_usd') or 0.0,
                heavy=collections.Counter(str(c.get('call')) for c in calls if HEAVY in str(c.get('model'))),
                usd_heavy=sum(c.get('usd') or 0 for c in calls if HEAVY in str(c.get('model'))),
                plan_heavy=bool(plan and plan[0]), plan_light=pl, plan_chars=plan_chars.get(ep['episode']),
                skip_light=sum(1 for e in skips if HEAVY not in str(e.get('model')) and 'haiku' in str(e.get('model'))),
                skip_heavy=sum(1 for e in skips if HEAVY in str(e.get('model'))),
                dear=kinds['dear_review_skipped'], code_pass=kinds['code_pass'], loops=loops, cost_loop=cost_at_last_loop,
                light_no=light_no, forced=bool(kinds['forced_refuse']), wall=ep.get('wall_seconds') or 0.0, after_heavy=after_heavy,
                whole_order=brief.get('budget') is not None,
                limit=30 * n + 8, all_calls=len(calls))

sizes = sorted({r['n'] for r in rows.values()})
of = lambda a, n: [r for k, r in rows.items() if k[1] == a and r['n'] == n]
q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))] if xs else 0.0
print(f'arms: {ref} (ceiling ${CEILING[ref]}, soft limit ${SOFT[ref]:.4f}) and {arm} (ceiling ${CEILING[arm]}, soft limit ${SOFT[arm]:.4f}); episodes: '
      + ', '.join(f'{a} {sum(1 for k in rows if k[1] == a)}' for a in (ref, arm)))

print('\n1. spending and outcomes, by the number of goals of the task')
print(f"   {'goals':>5s} {'arm':7s} {'episodes':>8s} {'goals met':>14s} {'complete':>9s} {'declined':>8s} {'steps med':>9s} | cost: {'mean':>7s} {'median':>7s} {'p90':>7s} {'max':>7s} | above $0.0264 {'$0.0342':>8s} {'$0.0377':>8s} | {'heavy share of cost':>19s}")
for n in sizes:
    for a in (ref, arm):
        rs = of(a, n)
        if not rs:
            continue
        cs = [r['cost'] for r in rs]
        g, t = sum(sum(r['goals'].values()) for r in rs), sum(len(r['goals']) for r in rs)
        print(f"   {n:5d} {a:7s} {len(rs):8d} {g:5d}/{t:4d} {g / t:4.0%} {sum(r['complete'] for r in rs):5d}/{len(rs):3d} {sum(r['declined'] for r in rs):8d} {q([r['steps'] for r in rs], .5):9.0f} |"
              f"       {sum(cs) / len(cs):7.4f} {q(cs, .5):7.4f} {q(cs, .9):7.4f} {max(cs):7.4f} | {sum(c > 0.0264 for c in cs):13d} {sum(c > 0.0342 for c in cs):8d} {sum(c > 0.0377 for c in cs):8d} |"
              f" {sum(r['usd_heavy'] for r in rs) / max(sum(cs), 1e-9):19.0%}")

print('\n2. the guard\'s events: episodes with each (and the heavy calls an episode made, by kind)')
print(f"   {'goals':>5s} {'arm':7s} {'episodes':>8s} {'plan by heavy':>13s} {'plan by light':>13s} {'no heavy call':>13s} {'refused light':>13s} {'refused heavy':>13s} {'dear review skipped':>19s} {'closed by code':>14s}   heavy calls an episode")
for n in sizes:
    for a in (ref, arm):
        rs = of(a, n)
        if not rs:
            continue
        kinds = collections.Counter()
        for r in rs:
            kinds.update(r['heavy'])
        print(f"   {n:5d} {a:7s} {len(rs):8d} {sum(r['plan_heavy'] for r in rs):13d} {sum(bool(r['plan_light']) for r in rs):13d} {sum(not r['heavy'] for r in rs):13d} {sum(bool(r['skip_light']) for r in rs):13d}"
              f" {sum(bool(r['skip_heavy']) for r in rs):13d} {sum(bool(r['dear']) for r in rs):19d} {sum(bool(r['code_pass']) for r in rs):14d}   "
              + ', '.join(f'{k} {v / len(rs):.2f}' for k, v in kinds.most_common()))

print('\n3. the plan as a heavy call: what the rule needs (cost so far + guess + STEP_ROOM x steps left), by size')
print('   the guess is recomputed from the logged plan request; cost so far and steps left are those the trace records when the light model planned')
print(f"   {'goals':>5s} {'episodes':>8s} {'prompt chars med':>16s} {'guess med':>10s} {'(min-max)':>17s} {'cost so far':>11s} {'steps left':>10s} {'of':>4s} {'needs med':>10s} | fits at $0.0377 up to a limit of / at $0.0489 up to")
fit_line = []
for n in sizes:
    rs = [r for k, r in rows.items() if r['n'] == n and r['plan_chars']]
    if not rs:
        continue
    guesses = [(r['plan_chars'] * 1e-6 + 0.012) * 1.25 for r in rs]
    pls = [r['plan_light'] for r in rs if r['plan_light']]
    bad = [abs((r['plan_chars'] * 1e-6 + 0.012) * 1.25 - r['plan_light']['guess']) for r in rs if r['plan_light']]
    before = q([p['cost'] for p in pls], .5) if pls else 0.002
    left = q([p['loop_room'] / STEP_ROOM for p in pls], .5) if pls else None
    g = q(guesses, .5)
    used = (30 * n + 8 - left) if left is not None else 4.0 * n
    most = [(c - before - g) / STEP_ROOM + used for c in (0.0377, 0.0489)]
    fit_line.append(f'{n}:{g:.4f}')
    print(f"   {n:5d} {len(rs):8d} {q([r['plan_chars'] for r in rs], .5):16.0f} {g:10.4f} {'(%.4f-%.4f)' % (min(guesses), max(guesses)):>17s} {before:11.4f} {('%.0f' % left) if left is not None else 'n/a':>10s} {30 * n + 8:4d}"
          f" {(before + g + (left if left is not None else 30 * n + 8 - used) * STEP_ROOM):10.4f} | {max(0, most[0]):6.0f} steps / {max(0, most[1]):6.0f} steps"
          + (f"   (recomputed guess against the recorded one: largest difference {max(bad):.4f} over {len(bad)})" if bad else ''))
print('   for race_by_size.py --fit: ' + ','.join(fit_line))

print('\n4. episodes in which a call of the light model was refused (the loop ends there for want of money)')
print(f"   {'goals':>5s} {'arm':7s} {'episodes':>8s} {'with a refusal':>14s} | at the refusal: {'cost med':>8s} {'guess med':>9s} {'seconds med':>11s} | {'ended declined':>14s} {'goals they met':>14s} | loop calls: {'mean, all':>9s} {'mean, refused':>13s}")
for n in sizes:
    for a in (ref, arm):
        rs = of(a, n)
        if not rs:
            continue
        no = [r for r in rs if r['light_no']]
        g, t = sum(sum(r['goals'].values()) for r in no), sum(len(r['goals']) for r in no)
        print(f"   {n:5d} {a:7s} {len(rs):8d} {len(no):14d} |                 {q([r['light_no']['cost'] for r in no], .5):8.4f} {q([r['light_no']['guess'] for r in no], .5):9.4f} {q([r['light_no'].get('at') or 0 for r in no], .5):11.0f} |"
              f" {sum(r['declined'] for r in no):14d} {('%d/%d' % (g, t)) if no else '-':>14s} |             {sum(r['loops'] for r in rs) / len(rs):9.1f} {(sum(r['loops'] for r in no) / len(no)) if no else 0:13.1f}")

print(f'\n5. pairs (the same cell, seed and task): goals met by {arm} only / by {ref} only')
zed = lambda w, l: (w - l) / math.sqrt(w + l) if w + l else 0.0
pairs = [(k, r, rows[(k[0], ref, k[2], k[3])]) for k, r in rows.items() if k[1] == arm and (k[0], ref, k[2], k[3]) in rows]


def tally(ps):
    w = sum(ok and not o['goals'].get(t) for _, r, o in ps for t, ok in r['goals'].items())
    l = sum((not ok) and bool(o['goals'].get(t)) for _, r, o in ps for t, ok in r['goals'].items())
    return w, l


for n in sizes:
    ps = [x for x in pairs if x[1]['n'] == n]
    if ps:
        w, l = tally(ps)
        print(f"   {n} goals: {len(ps):3d} paired episodes; goals {w:3d} / {l:3d} (z = {zed(w, l):+.2f}); whole tasks {sum(r['complete'] and not o['complete'] for _, r, o in ps)} / {sum(o['complete'] and not r['complete'] for _, r, o in ps)}")
w, l = tally(pairs)
print(f'   all sizes: {len(pairs)} paired episodes; goals {w} / {l} (z = {zed(w, l):+.2f})')
apart = [x for x in pairs if x[1]['whole_order'] != x[2]['whole_order']]
same = [x for x in pairs if x[1]['whole_order'] == x[2]['whole_order']]
if apart:
    w, l = tally(apart)
    print(f"   pairs in which one arm gave a budget to the whole order and the other did not (the first call of the episode): {len(apart)}"
          f" ({sum(r['whole_order'] for _, r, _ in apart)} by {arm}, {sum(o['whole_order'] for _, _, o in apart)} by {ref}); goals {w} / {l};"
          f" declined {arm} {sum(r['declined'] for _, r, _ in apart)}, {ref} {sum(o['declined'] for _, _, o in apart)}; sizes {sorted(collections.Counter(r['n'] for _, r, _ in apart).items())}")
    w, l = tally(same)
    print(f'   the other {len(same)} pairs: goals {w} / {l} (z = {zed(w, l):+.2f}); by size: '
          + '; '.join(f"{n} goals {tally([x for x in same if x[1]['n'] == n])[0]} / {tally([x for x in same if x[1]['n'] == n])[1]}" for n in sizes if any(x[1]['n'] == n for x in same)))
print(f'   the pairs by where a light call was refused ({ref}, {arm}): pairs, goals each arm met, declines')
for label, pick in ((f'{ref} only', lambda r, o: bool(o['light_no']) and not r['light_no']), ('both', lambda r, o: bool(o['light_no']) and bool(r['light_no'])),
                    (f'{arm} only', lambda r, o: bool(r['light_no']) and not o['light_no']), ('neither', lambda r, o: not r['light_no'] and not o['light_no'])):
    ps = [x for x in same if pick(x[1], x[2])]
    if ps:
        t = sum(len(r['goals']) for _, r, _ in ps)
        print(f"      {label:10s} {len(ps):3d} pairs; {ref} met {sum(sum(o['goals'].values()) for _, _, o in ps)}/{t}, declined {sum(o['declined'] for _, _, o in ps)}; "
              f"{arm} met {sum(sum(r['goals'].values()) for _, r, _ in ps)}/{t}, declined {sum(r['declined'] for _, r, _ in ps)}; cost {ref} ${sum(o['cost'] for _, _, o in ps) / len(ps):.4f}, {arm} ${sum(r['cost'] for _, r, _ in ps) / len(ps):.4f}")
print(f"   episodes with a light call refused: {ref} {sum(bool(o['light_no']) for _, _, o in pairs)} of {len(pairs)}, {arm} {sum(bool(r['light_no']) for _, r, _ in pairs)};"
      f" declined: {ref} {sum(o['declined'] for _, _, o in pairs)}, {arm} {sum(r['declined'] for _, r, _ in pairs)} (of which with the whole-order reading: {sum(r['declined'] for _, r, _ in apart)})")

print('\n6. the lines kept')
for a in (ref, arm):
    rs = [r for k, r in rows.items() if k[1] == a]
    if rs:
        print(f"   {a:7s} episodes {len(rs):4d}; dearest episode ${max(r['cost'] for r in rs):.4f}; the most spent when a heavy call had just been paid ${max(r['after_heavy'] for r in rs):.4f}; "
              f"episodes above $0.0377: {sum(r['cost'] > 0.0377 for r in rs)}; longest episode {max(r['wall'] for r in rs):.0f} s, past 175 s: {sum(r['wall'] > 175 for r in rs)}")
