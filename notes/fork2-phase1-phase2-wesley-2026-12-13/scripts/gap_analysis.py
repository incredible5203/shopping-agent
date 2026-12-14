"""Why two arms that should behave alike differ in passes: where the difference sits, and how large chance is.

Written for one question: on the four clean cells the arm with the spelling rule (k3) passed 16 fewer episodes of
480 than the arm with the planner rule alone (k1). Reads run folders CELL-ARM-sSEED under the roots given, cells A
to D, whole episodes only: episodes in which no model call was refused for the key's limit (status 403) or for
lack of credit on the account (status 402).

  1. each arm's totals, split into tasks with a held-back need (where the interview can change the verdict) and
     tasks without one;
  2. what the arms did before the order on tasks without a need (plan, searches, listings shown and opened, steps,
     cost, heavy judgments), and where the accepted listing was lost;
  3. the difference between the two arms against what chance alone gives: the standard deviation of a difference of
     two independent runs with the same pass probability per cell and task, estimated from all runs read;
  4. with a second root for the same arms: each arm against its own second run, and the difference in each run.

usage: python3 -I -B gap_analysis.py ARM_A ARM_B ROOT [SECOND_ROOT] [--also ARM]
"""
import collections
import glob
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

args = sys.argv[1:]
also = []
while '--also' in args:
    i = args.index('--also')
    also.append(args[i + 1])
    del args[i:i + 2]
arm_a, arm_b, roots = args[0], args[1], args[2:]
STORE = RW.Store.get()
NEED = {t for t, v in STORE.tasks.items() if v.get('hidden_needs')}


def read(root, arm):
    out = {}
    for run in sorted(glob.glob(f'{root.rstrip("/")}/*-{arm}-s[0-9]')):
        if not os.path.isdir(run) or not os.path.exists(run + '/episodes.jsonl') or not os.path.exists(run + '/calls.jsonl'):
            continue
        cell, _, seed = os.path.basename(run).rsplit('-', 2)
        if cell not in ('A', 'B', 'C', 'D'):
            continue
        refused = {json.loads(l).get('episode') for l in open(run + '/calls.jsonl') if '"status": 403' in l or '"status": 402' in l}
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            if ep['episode'] in refused or not (ep.get('cost_usd') or 0):
                continue
            task = ep['task']
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
            world = json.load(open(f"{run}/worlds/{ep['slot']}-{task}.json"))
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            heard = 0
            for need in STORE.tasks[task].get('hidden_needs') or []:
                texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
                value = str(need.get('value') or '').lower()
                heard += any(r in texts or (value and value in str(r).lower()) for r in world.get('replies') or [])
            out[(cell, seed, task)] = dict(
                ok=bool(ep['verdict'].get('correct')), cat=ep['verdict'].get('category'), cost=ep.get('cost_usd') or 0.0, steps=len(ep.get('world_calls') or []),
                searches=sum(1 for c in world['canonical_calls'] if c.get('name') == 'find_goods'),
                opened=sum(1 for c in world['canonical_calls'] if c.get('name') in ('detail_product', 'contrast_products')),
                heavy=sum(1 for c in calls if str(c.get('call')).startswith('check') and 'sonnet' in str(c.get('model'))),
                refused=sum(1 for e in trace if e.get('kind') == 'spend_skip'), value_taken=any(e.get('kind') == 'value_search' for e in trace), heard=heard,
                respelt=sum(1 for e in trace if e.get('kind') == 'respelt'), left_out=sum(len(e.get('labels') or []) for e in trace if e.get('kind') == 'plan_unlisted'))
    return out


def pass_rates(sets):
    """the pass rate of every cell and task, over all runs read"""
    pool = collections.defaultdict(list)
    for data in sets:
        for (cell, seed, task), r in data.items():
            pool[(cell, task)].append(r['ok'])
    return {k: sum(xs) / len(xs) for k, xs in pool.items()}


def chance_sd(rates, keys):
    """sd of (run X minus run Y) over these pairs when both runs have the same pass probability for each cell and task"""
    return math.sqrt(sum(2 * rates[(cell, task)] * (1 - rates[(cell, task)]) for cell, seed, task in keys))


def compare(name, x, y, pick, rates):
    keys = [k for k in x if k in y and pick(k[2])]
    sd = chance_sd(rates, keys)
    w = sum(1 for k in keys if x[k]['ok'] and not y[k]['ok'])
    l = sum(1 for k in keys if y[k]['ok'] and not x[k]['ok'])
    print(f"   {name:44s} pairs {len(keys):4d}; passed {sum(x[k]['ok'] for k in keys):4d} against {sum(y[k]['ok'] for k in keys):4d}; differ in {w + l:3d} ({(w + l) / max(len(keys), 1):4.0%}); "
          f"net {w - l:+4d}" + (f"; chance gives a standard deviation of {sd:.1f}, so this is {(w - l) / sd:+.2f} of them" if sd else ''))
    return w - l


KINDS = (('all tasks', lambda t: True), ('tasks with a held-back need', lambda t: t in NEED), ('tasks without one', lambda t: t not in NEED))
runs = {(root, arm): read(root, arm) for root in roots for arm in [arm_a, arm_b] + also}
runs = {k: v for k, v in runs.items() if v}
every = list(runs.values())
RATES = pass_rates(every)
print(f'runs read: ' + ', '.join(f'{os.path.basename(r.rstrip("/"))}:{a} {len(v)}' for (r, a), v in runs.items()))
print('\n1. passes by kind of task')
for name, pick in KINDS:
    print(f'   {name}: ' + ', '.join(f"{os.path.basename(r.rstrip('/'))}:{a} {sum(x['ok'] for k, x in v.items() if pick(k[2]))} of {sum(1 for k in v if pick(k[2]))}" for (r, a), v in runs.items()))
print('\n2. tasks without a held-back need: what each run did (means per episode unless said)')
print('   run            episodes   a value taken from an answer   keys respelt   labels left out   searches   opened   steps   cost     heavy judgments   refused heavy calls   unjudged orders')
for (r, a), v in runs.items():
    rs = [x for k, x in v.items() if k[2] not in NEED]
    n = len(rs)
    m = lambda f: sum(x[f] for x in rs) / n
    print(f"   {os.path.basename(r.rstrip('/')) + ':' + a:14s} {n:6d}       {sum(x['value_taken'] for x in rs):6d}                    {sum(x['respelt'] for x in rs):5d}          {sum(x['left_out'] for x in rs):5d}          "
          f"{m('searches'):5.2f}     {m('opened'):5.2f}   {m('steps'):5.2f}   {m('cost'):.4f}       {sum(x['heavy'] for x in rs):4d}               {sum(x['refused'] for x in rs):4d}               {sum(x['cat'] == 'unjudged' for x in rs):4d}")
print('\n3. the difference between the two arms, against chance')
for root in roots:
    x, y = runs.get((root, arm_b)), runs.get((root, arm_a))
    if not x or not y:
        continue
    print(f'  in {os.path.basename(root.rstrip("/"))}: {arm_b} against {arm_a}')
    for name, pick in KINDS:
        compare(name, x, y, pick, RATES)
if len(roots) > 1:
    print('\n4. the same arm run twice (same cells, seeds and tasks)')
    for arm in [arm_a, arm_b] + also:
        x, y = runs.get((roots[1], arm)), runs.get((roots[0], arm))
        if not x or not y:
            continue
        print(f'  {arm}: second run against first run')
        for name, pick in KINDS:
            compare(name, x, y, pick, RATES)
    xs = [runs.get((root, arm_b)) for root in roots]
    ys = [runs.get((root, arm_a)) for root in roots]
    if all(xs) and all(ys):
        print(f'  both runs together: {arm_b} against {arm_a}')
        for name, pick in KINDS:
            net = pairs = a_tot = b_tot = 0
            var = 0.0
            for x, y in zip(xs, ys):
                keys = [k for k in x if k in y and pick(k[2])]
                net += sum(1 for k in keys if x[k]['ok'] and not y[k]['ok']) - sum(1 for k in keys if y[k]['ok'] and not x[k]['ok'])
                pairs += len(keys)
                var += chance_sd(RATES, keys) ** 2
                a_tot += sum(y[k]['ok'] for k in keys)
                b_tot += sum(x[k]['ok'] for k in keys)
            sd = math.sqrt(var)
            print(f'   {name:44s} pairs {pairs:4d}; passed {b_tot} against {a_tot}; net {net:+4d}; chance gives a standard deviation of {sd:.1f}, so this is {net / sd:+.2f} of them')
